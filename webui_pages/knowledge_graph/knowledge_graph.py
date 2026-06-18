# webui_pages/knowledge_graph.py
import streamlit as st
from neo4j import GraphDatabase
from streamlit_agraph import agraph, Node, Edge, Config

# ===============================
# 配置（按需修改）
# ===============================
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USERNAME = "neo4j"
NEO4J_PASSWORD = "neo4j"

# 可接受的标签（用于安全地拼接到 Cypher）
ALLOWED_LABELS = ["Knowledge", "Level1", "Level2", "Level3", "Level4"]

# ===============================
# Neo4j 工具函数
# ===============================
def get_driver():
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))


def run_query(query, params=None):
    driver = get_driver()
    try:
        with driver.session() as session:
            return list(session.run(query, params or {}))
    finally:
        driver.close()


# ===============================
# 从 Neo4j 加载图数据（返回 streamlit_agraph 的 Node / Edge 列表）
# ===============================

def load_graph_from_neo4j():
    nodes = []
    edges = []
    level_colors = {
        "Level1": "#cc66ff",
        "Level2": "#66cc66",
        "Level3": "#4db8ff",
        "Level4": "#ffb3d9",
    }

    try:
        node_records = run_query("MATCH (n) RETURN id(n) AS id, labels(n) AS labels, n.name AS name")
        for r in node_records:
            nid = str(r["id"])
            label = r["name"] or nid
            color = "#999999"
            for lab in r["labels"]:
                if lab in level_colors:
                    color = level_colors[lab]
            nodes.append(Node(id=nid, label=label, size=25, color=color))

        # 注意：我们不把关系 label 设置为节点 id，在 agraph 上显示为文本（type）
        edge_records = run_query(
            "MATCH (a)-[r]->(b) RETURN id(a) AS a, id(b) AS b, type(r) AS type"
        )
        for r in edge_records:
            edges.append(Edge(source=str(r["a"]), target=str(r["b"]), label=r["type"]))
    except Exception as e:
        st.error(f"加载图数据失败：{e}")

    return nodes, edges


# ===============================
# 侧栏：节点编辑 / 新增 / 关系操作（始终显示新增表单）
# ===============================
def sidebar_node_editor():
    st.sidebar.title("节点与关系编辑")

    # 初始化 session_state
    if "selected_node" not in st.session_state:
        st.session_state.selected_node = None

    selected = st.session_state.get("selected_node")

    # 始终提供：新增节点（独立区域）
    st.sidebar.markdown("## ➕ 新增节点")
    with st.sidebar.form("form_new_node"):
        new_name = st.text_input("节点名称（新增）", key="new_node_name")
        new_label = st.selectbox("节点标签", ALLOWED_LABELS, index=0, key="new_node_label")
        new_desc = st.text_area("描述（可选）", key="new_node_desc", height=60)
        create_node = st.form_submit_button("创建节点")
    if create_node:
        if not new_name or not new_name.strip():
            st.sidebar.error("请填写节点名称")
        else:
            try:
                label = new_label if new_label in ALLOWED_LABELS else "Knowledge"
                # 不能参数化 label；使用 f-string 但保证 label 来自白名单
                run_query(f"CREATE (n:{label} {{name:$name, description:$desc}}) RETURN id(n) AS id",
                          {"name": new_name.strip(), "desc": new_desc or ""})
                st.sidebar.success("节点创建成功")
                # 清空选中并刷新页面以看到新节点
                st.session_state.selected_node = None
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"创建失败：{e}")

    st.sidebar.markdown("---")

    # 始终提供：新增关系（独立区域）
    st.sidebar.markdown("## ➕ 新增关系")
    with st.sidebar.form("form_new_rel"):
        rel_src = st.text_input("起始节点名称（存在）", key="always_rel_src")
        rel_tgt = st.text_input("目标节点名称（存在）", key="always_rel_tgt")
        rel_type = st.text_input("关系类型", value="HAS_SUBPOINT", key="always_rel_type")
        create_rel = st.form_submit_button("创建关系")
    if create_rel:
        if not rel_src.strip() or not rel_tgt.strip():
            st.sidebar.error("请填写起始/目标节点名称")
        else:
            try:
                run_query(
                    f"""
                    MATCH (a {{name:$src}}), (b {{name:$tgt}})
                    MERGE (a)-[r:{rel_type}]->(b)
                    """,
                    {"src": rel_src.strip(), "tgt": rel_tgt.strip()},
                )
                st.sidebar.success("关系已创建")
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"创建关系失败：{e}")

    st.sidebar.markdown("---")

    # 取消选择按钮（放在新增区域下，方便回到“新增”模式）
    if st.sidebar.button("↩ 取消当前选中"):
        if st.session_state.get("selected_node") is not None:
            st.session_state.selected_node = None
            st.rerun()

    st.sidebar.markdown("---")

    # 如果没有选中节点，提示并结束（但新增表单仍然可用）
    if not selected:
        st.sidebar.info("未选中节点。点击图中节点以选中，或在上面新增节点/关系。")
        return

    # ---------- 选中节点的详情与操作 ----------
    st.sidebar.success(f"已选中节点 ID: {selected}")

    # 拉取当前节点信息（包含 description）
    try:
        recs = run_query(
            "MATCH (n) WHERE id(n) = $id RETURN labels(n) AS labels, n.name AS name, n.description AS description",
            {"id": int(selected)}
        )
    except Exception as e:
        st.sidebar.error(f"读取节点失败：{e}")
        st.session_state.selected_node = None
        return

    if not recs:
        st.sidebar.error("选中的节点在数据库中不存在（可能被删除）")
        st.session_state.selected_node = None
        return

    labels = recs[0].get("labels", [])
    name = recs[0].get("name") or ""
    description = recs[0].get("description") or ""

    st.sidebar.write("标签：", labels)
    st.sidebar.write("名称：", name)
    st.sidebar.write("描述：", description)

    # 列出与该节点相关的关系（用节点名替代数字 id），并支持删除
    st.sidebar.markdown("### 相关关系（出/入）")
    try:
        rels = run_query(
            """
            MATCH (a)-[r]->(b)
            WHERE id(a)=$id OR id(b)=$id
            RETURN id(r) AS rid, id(a) AS a_id, a.name AS a_name, id(b) AS b_id, b.name AS b_name, type(r) AS type
            """,
            {"id": int(selected)}
        )
        if rels:
            for r in rels:
                # 显示方向与节点名字
                if r["a_id"] == int(selected):
                    # outgoing
                    other_name = r["b_name"] or str(r["b_id"])
                    display = f"({r['rid']}) {name} → [{r['type']}] {other_name}"
                else:
                    # incoming
                    other_name = r["a_name"] or str(r["a_id"])
                    display = f"({r['rid']}) {other_name} ← [{r['type']}] {name}"

                st.sidebar.write(display)
                delete_key = f"del_rel_{r['rid']}"
                if st.sidebar.button(f"删除关系 {r['rid']}", key=delete_key):
                    try:
                        run_query("MATCH ()-[rr]->() WHERE id(rr)=$rid DELETE rr", {"rid": int(r["rid"])})
                        st.sidebar.success("关系已删除")
                        st.rerun()
                    except Exception as e:
                        st.sidebar.error(f"删除关系失败：{e}")
        else:
            st.sidebar.write("无相关关系")
    except Exception as e:
        st.sidebar.error(f"读取关系失败：{e}")

    st.sidebar.markdown("---")

    # 编辑表单（使用 form 批量提交）
    with st.sidebar.form("edit_node_form"):
        new_name = st.text_input("修改节点名称", value=name, key="edit_name")
        new_desc = st.text_area("修改描述", value=description, key="edit_desc", height=100)
        save = st.form_submit_button("保存修改")
    if save:
        if not new_name.strip():
            st.sidebar.error("名称不能为空")
        else:
            try:
                run_query("MATCH (n) WHERE id(n)=$id SET n.name=$name, n.description=$desc",
                          {"id": int(selected), "name": new_name.strip(), "desc": new_desc or ""})
                st.sidebar.success("节点已更新")
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"保存失败：{e}")

    # 删除节点按钮
    if st.sidebar.button("🗑 删除节点"):
        try:
            run_query("MATCH (n) WHERE id(n)=$id DETACH DELETE n", {"id": int(selected)})
            st.sidebar.success("节点已删除")
            st.session_state.selected_node = None
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"删除失败：{e}")

    st.sidebar.markdown("---")

    # 添加以该节点为起点的关系（快速关联），使用下拉选择目标节点名（避免手打错误）
    st.sidebar.markdown("### 从该节点创建关系")
    try:
        # 拉取所有节点名用于下拉
        names = [r["name"] for r in run_query("MATCH (n) RETURN n.name AS name") if r["name"]]
    except Exception:
        names = []
    tgt_name = st.sidebar.selectbox("选择目标节点（名称）", options=[""] + names, key="add_rel_tgt")
    rel_type2 = st.sidebar.text_input("关系类型", value="HAS_SUBPOINT", key="add_rel_type")
    if st.sidebar.button("创建关系（从已选节点）"):
        if not tgt_name:
            st.sidebar.error("请选择目标节点")
        else:
            try:
                run_query(
                    f"""
                    MATCH (a) WHERE id(a)=$id
                    MATCH (b {{name:$tgt}})
                    MERGE (a)-[r:{rel_type2}]->(b)
                    """,
                    {"id": int(selected), "tgt": tgt_name},
                )
                st.sidebar.success("关系已创建")
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"创建关系失败：{e}")


# ===============================
# 页面主逻辑（使用 streamlit-agraph）
# ===============================
def knowledge_graph_page(api=None, is_lite=None):
    # st.title("知识图谱交互编辑（streamlit-agraph）")

    # 初始化 selected_node
    if "selected_node" not in st.session_state:
        st.session_state.selected_node = None

    # 先渲染侧栏控件（包含新增表单）
    sidebar_node_editor()

    # 主区放图
    st.markdown("**图谱（点击节点进行选中）**")

    # 提供一个取消选择的显式按钮在主区（方便快速回到新增模式）
    # col_left, col_right = st.columns([9, 1])
    # with col_right:
    #     if st.button("↩ 取消选中"):
    #         if st.session_state.get("selected_node") is not None:
    #             st.session_state.selected_node = None
    #             st.rerun()

    # 加载图数据
    nodes, edges = load_graph_from_neo4j()

    config = Config(
        width="100%",
        height=650,
        directed=True,
        nodeHighlightBehavior=True,
        highlightColor="#F7A7A6",
        collapsible=True,
        staticGraph=False,
    )

    # 渲染图并返回选中结果
    selected = agraph(nodes=nodes, edges=edges, config=config)

    # 解析 selected（兼容不同返回类型）
    sel_id = None
    if selected:
        if isinstance(selected, dict) and "id" in selected:
            sel_id = selected["id"]
        elif isinstance(selected, str):
            sel_id = selected
        elif isinstance(selected, list) and len(selected) > 0:
            sel_id = selected[0]

    # 更新 session_state 但不立刻 rerun（前端交互已触发一次 rerun）
    if sel_id:
        if st.session_state.get("selected_node") != sel_id:
            st.session_state.selected_node = sel_id
            # 不调用 st.rerun() —— 保持稳定（Streamlit 在交互后会自动重跑一次）
    else:
        # 当 selected 为 falsy（例如用户点击空白或取消选择），不要频繁触发 rerun：
        # 我们仅在 session_state 上还有旧选中时，才清除并不触发 rerun（用户可手动点击取消或用侧栏按钮）
        pass

    # 刷新按钮（在图下方）
    cols = st.columns([1, 10])
    with cols[0]:
        if st.button("刷新"):
            st.session_state.selected_node = None
            st.rerun()


# ===============================
# 入口
# ===============================
def main():
    knowledge_graph_page()


if __name__ == "__main__":
    main()