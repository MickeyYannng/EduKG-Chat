# webui_pages/knowledge_graph.py
import streamlit as st
from neo4j import GraphDatabase
from pyvis.network import Network
import os
import json
from typing import List, Dict

# ===============================
# Neo4j 配置（按需修改）
# ===============================
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USERNAME = "neo4j"
NEO4J_PASSWORD = "neo4j"

GRAPH_HTML_PATH = "graph.html"  # PyVis 输出文件（相对路径）


# ===============================
# Neo4j 工具函数
# ===============================
def get_driver():
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))


def run_query(query: str, params: dict = None):
    """
    执行查询并返回记录列表（每条为 neo4j.Record）
    """
    driver = get_driver()
    try:
        with driver.session() as session:
            result = session.run(query, params or {})
            return list(result)
    finally:
        driver.close()


def fetch_all_nodes() -> List[Dict]:
    """
    返回所有节点的简要信息（id, name, labels, props(dict)）
    """
    query = """
        MATCH (n)
        RETURN id(n) AS id, labels(n) AS labels, n.name AS name, properties(n) AS props
        ORDER BY n.name
    """
    rows = run_query(query)
    out = []
    for r in rows:
        out.append({
            "id": r["id"],
            "name": r["name"] or f"node_{r['id']}",
            "labels": r["labels"],
            "props": r["props"] or {}
        })
    return out


def fetch_node_by_name(name: str) -> Dict:
    query = """
        MATCH (n {name: $name})
        RETURN id(n) AS id, labels(n) AS labels, n.name AS name, properties(n) AS props
        LIMIT 1
    """
    rows = run_query(query, {"name": name})
    if not rows:
        return {}
    r = rows[0]
    return {"id": r["id"], "name": r["name"], "labels": r["labels"], "props": r["props"] or {}}


def fetch_all_relations() -> List[Dict]:
    """
    返回所有关系的简要信息（用于展示或构建下拉框）
    """
    query = """
        MATCH (a)-[r]->(b)
        RETURN id(r) AS id, type(r) AS type, a.name AS a_name, b.name AS b_name
    """
    rows = run_query(query)
    out = []
    for r in rows:
        out.append({"id": r["id"], "type": r["type"], "a": r["a_name"], "b": r["b_name"]})
    return out


# ===============================
# HTML 读取兼容函数
# ===============================
def load_html_safe(path: str) -> str:
    if not os.path.exists(path):
        return "<p>尚未生成图谱，可点击“刷新图谱”生成。</p>"
    for enc in ["utf-8", "gbk", "latin-1"]:
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    # 最后兜底（忽略解码错误）
    with open(path, "rb") as f:
        raw = f.read()
    try:
        return raw.decode("utf-8", errors="ignore")
    except Exception:
        return "<p>无法加载图谱文件</p>"


# ===============================
# 图谱可视化（PyVis，用作只读展示）
# ===============================
def render_graph(container):
    """
    在 container 中渲染 PyVis 生成的 HTML（使用 container 来确保“替换而非追加”）
    """
    nodes = fetch_all_nodes()
    relations = fetch_all_relations()

    net = Network(height="600px", width="100%", directed=True)
    # 简单颜色映射，可按需扩展
    level_colors = {
        "Level1": "#cc66ff",
        "Level2": "#66cc66",
        "Level3": "#4db8ff",
        "Level4": "#ffb3d9",
    }

    # 添加节点
    for n in nodes:
        color = "gray"
        for lab in n["labels"]:
            if lab in level_colors:
                color = level_colors[lab]
                break
        # 把属性以 JSON 放进 title，鼠标悬停可看见详情
        title = json.dumps(n["props"], ensure_ascii=False, indent=2) if n["props"] else ""
        # 使用 node id 作为 pyvis 节点 id，label 显示 name
        net.add_node(n["id"], label=n["name"], title=title, color=color, shape="dot")

    # 添加边（显示关系类型）
    for r in relations:
        # a 或 b 可能为 None（若某些节点没有 name）
        if r["a"] is None or r["b"] is None:
            continue
        # 查找对应的 node ids
        # PyVis 这里使用 id 值（上面用 id 作为 node id）
        # 直接用数据库 id 作为节点 id 是可行的
        # 但若 name 重复可能存在风险，因此尽量保证 name 唯一
        # 我们在上方都采用 id 做唯一标识
        # 使用 label 展示 relation type
        # net.add_edge expects source and target ids
        try:
            # ids are integers already
            src_id = next(x["id"] for x in nodes if x["name"] == r["a"])
            tgt_id = next(x["id"] for x in nodes if x["name"] == r["b"])
            net.add_edge(src_id, tgt_id, title=r["type"], label=r["type"])
        except StopIteration:
            # 找不到对应 id（极少发生）
            continue

    # 保存并展示
    net.save_graph(GRAPH_HTML_PATH)
    html = load_html_safe(GRAPH_HTML_PATH)

    # 使用 container 确保替换而不是多次追加 iframe
    with container:
        st.components.v1.html(html, height=600)


# ===============================
# 页面主逻辑：图 + 侧栏选择联动 + 编辑表单
# ===============================
def knowledge_graph_page(api=None, is_lite=None):
    # st.title("知识图谱交互编辑页（图谱可视化 + 侧栏编辑）")

    # 初始化 session_state 控制项
    if "need_refresh" not in st.session_state:
        st.session_state.need_refresh = True
    if "selected_node" not in st.session_state:
        st.session_state.selected_node = None

    tabs = st.tabs([
        "图谱可视化",
        "节点管理",
        "关系管理",
    ])

    # -------------------------------
    # Tab 0：图谱展示（主区域），右侧为节点选择 & 编辑面板
    # -------------------------------
    with tabs[0]:
        st.info("可视化展示（左） + 侧栏交互（右）。在侧栏选择一个节点即可加载并编辑该节点。")
        cols = st.columns([3, 1])  # 左 3:1 右侧栏用于选择与编辑

        # 左侧：图谱显示（使用固定占位符，渲染替换）
        graph_container = cols[0].empty()

        # 刷新按钮（将触发重新生成图并在 container 中替换）
        if cols[0].button("刷新图谱"):
            st.session_state.need_refresh = True

        # 初次或需要刷新时渲染图
        if st.session_state.need_refresh:
            render_graph(graph_container)
            st.session_state.need_refresh = False
        else:
            # 仍然渲染一次以确保占位符里有内容（不会叠加），如果 HTML 文件不存在也会提示
            render_graph(graph_container)

        # 右侧：节点选择 & 编辑
        with cols[1]:
            st.subheader("节点选择（点击以加载）")
            nodes = fetch_all_nodes()
            node_names = [n["name"] for n in nodes]
            if not node_names:
                st.warning("当前图谱无节点。可在“节点管理”页新增节点或刷新。")
                return

            # 选择框（等同于在图中点击节点）
            selected = st.selectbox("选择节点：", ["—— 请选择 ——"] + node_names, key="node_select_box")
            if selected != "—— 请选择 ——":
                # 当用户从下拉选择时，把选中的节点写入 session_state.selected_node
                st.session_state.selected_node = selected

            # 也允许通过搜索输入快速定位（可选）
            q = st.text_input("搜索节点（回车选择）")
            if q:
                # 如果输入是已有节点名，立即选择
                if q in node_names:
                    st.session_state.selected_node = q

            # 当前选中节点信息
            if st.session_state.selected_node:
                node_info = fetch_node_by_name(st.session_state.selected_node)
                if not node_info:
                    st.error("未能读取该节点详细信息（可能已被删除）。")
                else:
                    st.markdown(f"**节点：** {node_info['name']}")
                    st.markdown(f"**标签：** {', '.join(node_info['labels']) if node_info['labels'] else '无'}")
                    st.markdown("**属性：**")
                    if node_info["props"]:
                        for k, v in node_info["props"].items():
                            st.write(f"- **{k}**: {v}")
                    else:
                        st.write("无属性")

                    st.markdown("---")
                    st.subheader("编辑面板（自动填充）")

                    # 修改名称
                    new_name = st.text_input("修改名称为：", value=node_info["name"], key="edit_name")
                    if st.button("保存新名称"):
                        if new_name.strip() == "":
                            st.error("节点名称不能为空。")
                        else:
                            run_query("MATCH (n {name:$old}) SET n.name=$new", {"old": node_info["name"], "new": new_name})
                            st.success("节点名称已更新。")
                            # 更新 session_state 选中项并触发刷新
                            st.session_state.selected_node = new_name
                            st.session_state.need_refresh = True

                    # 添加 / 更新属性（一次一个键值对）
                    st.markdown("添加 / 更新属性")
                    prop_key = st.text_input("属性名", key="prop_key")
                    prop_value = st.text_input("属性值", key="prop_value")
                    if st.button("保存属性"):
                        if not prop_key:
                            st.error("请填写属性名")
                        else:
                            # 使用 SET n += $map 来合并属性
                            run_query("MATCH (n {name:$name}) SET n += $props", {"name": node_info["name"], "props": {prop_key: prop_value}})
                            st.success("属性已保存")
                            st.session_state.need_refresh = True

                    # 删除节点（带确认）
                    st.markdown("删除节点（危险操作）")
                    if st.button("删除该节点（DETACH DELETE）"):
                        run_query("MATCH (n {name:$name}) DETACH DELETE n", {"name": node_info["name"]})
                        st.success("节点已删除")
                        st.session_state.selected_node = None
                        st.session_state.need_refresh = True

                    # 快速建关系（从当前节点出发）
                    st.markdown("---")
                    st.subheader("从当前节点创建关系")
                    rel_type = st.text_input("关系类型（如 HAS_SUBPOINT）", value="HAS_SUBPOINT", key="new_rel_type")
                    target = st.selectbox("目标节点：", ["—— 请选择 ——"] + node_names, key="new_rel_target")
                    if st.button("创建关系（从当前节点出发）"):
                        if target == "—— 请选择 ——":
                            st.error("请选择目标节点")
                        else:
                            run_query(
                                f"""
                                MATCH (a {{name:$src}}), (b {{name:$tgt}})
                                MERGE (a)-[:{rel_type}]->(b)
                                """,
                                {"src": node_info["name"], "tgt": target}
                            )
                            st.success("关系已创建")
                            st.session_state.need_refresh = True

            else:
                st.info("请选择或搜索一个节点以查看/编辑其详情。")

    # -------------------------------
    # Tab 1：节点 CRUD（备用页面）
    # -------------------------------
    with tabs[1]:
        st.subheader("节点管理（新增 / 批量操作）")
        with st.expander("➕ 新增节点", expanded=True):
            name = st.text_input("节点名称（新增）", key="add_name")
            level = st.selectbox("节点层级", ["Level1", "Level2", "Level3", "Level4"], key="add_level")
            if st.button("新增节点（MERGE）", key="add_node"):
                if not name.strip():
                    st.error("节点名称不能为空")
                else:
                    run_query(f"MERGE (n:Knowledge:{level} {{name:$name}})", {"name": name})
                    st.success("节点已创建")
                    st.session_state.need_refresh = True

        with st.expander("批量导入（CSV -> Neo4j）"):
            st.write("保留你以前的 CSV 自动构建逻辑可以放在这里（按需实现）")
            # 这里先留空或实现你原有的 CSV 加载按钮

    # -------------------------------
    # Tab 2：关系 CRUD（备用）
    # -------------------------------
    with tabs[2]:
        st.subheader("关系管理（手动）")
        nodes = fetch_all_nodes()
        names = [n["name"] for n in nodes]
        if not names:
            st.info("当前没有节点，无法管理关系。")
            return

        src = st.selectbox("起始节点", ["—— 请选择 ——"] + names, key="rel_src")
        tgt = st.selectbox("目标节点", ["—— 请选择 ——"] + names, key="rel_tgt")
        rel_type = st.text_input("关系类型", value="HAS_SUBPOINT", key="rel_type_input")

        if st.button("创建关系（手动）"):
            if src == "—— 请选择 ——" or tgt == "—— 请选择 ——":
                st.error("请选择起始/目标节点")
            else:
                run_query(f"MATCH (a {{name:$src}}), (b {{name:$tgt}}) MERGE (a)-[:{rel_type}]->(b)", {"src": src, "tgt": tgt})
                st.success("关系创建成功")
                st.session_state.need_refresh = True

        st.markdown("---")
        del_src = st.selectbox("删除关系：起始节点", ["—— 请选择 ——"] + names, key="del_rel_src")
        del_tgt = st.selectbox("删除关系：目标节点", ["—— 请选择 ——"] + names, key="del_rel_tgt")
        del_rel_type = st.text_input("删除关系类型", value="HAS_SUBPOINT", key="del_rel_type_input")
        if st.button("删除关系（手动）"):
            if del_src == "—— 请选择 ——" or del_tgt == "—— 请选择 ——":
                st.error("请选择起始/目标节点")
            else:
                run_query(f"MATCH (a {{name:$src}})-[r:{del_rel_type}]->(b {{name:$tgt}}) DELETE r", {"src": del_src, "tgt": del_tgt})
                st.success("关系删除成功")
                st.session_state.need_refresh = True


# 入口
def main():
    knowledge_graph_page()


if __name__ == "__main__":
    main()
