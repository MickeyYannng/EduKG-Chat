# webui_pages/knowledge_graph.py
import streamlit as st
from neo4j import GraphDatabase
from pyvis.network import Network

# ===============================
# Neo4j 配置
# ===============================
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USERNAME = "neo4j"
NEO4J_PASSWORD = "neo4j"


# ===============================
# Neo4j 工具函数
# ===============================
def get_driver():
    return GraphDatabase.driver(
        NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

def load_html_safe(path):
    for enc in ["utf-8", "gbk", "latin-1"]:
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    return "<p>无法加载图谱文件</p>"
def run_query(query, params=None):
    driver = get_driver()
    with driver.session() as session:
        result = session.run(query, params or {})
        return list(result)


# ===============================
# 图谱可视化（只读）
# ===============================
def render_graph(container):
    driver = get_driver()
    net = Network(height="600px", width="100%", directed=True)

    level_colors = {
        "Level1": "#cc66ff",
        "Level2": "#66cc66",
        "Level3": "#4db8ff",
        "Level4": "#ffb3d9",
    }

    with driver.session() as session:
        nodes = session.run("MATCH (n) RETURN n")
        for record in nodes:
            n = record["n"]
            color = "gray"
            for label in n.labels:
                if label in level_colors:
                    color = level_colors[label]
            net.add_node(
                n.id,
                label=n.get("name", str(n.id)),
                color=color
            )

        edges = session.run("MATCH (a)-[r]->(b) RETURN a, r, b")
        for record in edges:
            net.add_edge(record["a"].id, record["b"].id, label=record["r"].type)

    net.save_graph("graph.html")
    html = load_html_safe("graph.html")

    with container:
        st.components.v1.html(html, height=600)

    driver.close()


# ===============================
# 页面主逻辑
# ===============================
def knowledge_graph_page(api=None, is_lite=None):
    # st.title("知识图谱交互编辑页")

    tabs = st.tabs([
        "图谱可视化",
        "节点管理",
        "关系管理",
    ])

    # -------------------------------
    # Tab 1：图谱展示
    # -------------------------------
    with tabs[0]:
        st.info("当前知识图谱结构")
        graph_container = st.empty()  # 固定占位符
        if st.button("刷新图谱"):
            render_graph(graph_container)

        render_graph(graph_container)

    # -------------------------------
    # Tab 2：节点 CRUD
    # -------------------------------
    with tabs[1]:
        st.subheader("节点管理")

        with st.expander("➕ 新增节点", expanded=True):
            name = st.text_input("节点名称")
            level = st.selectbox(
                "节点层级", ["Level1", "Level2", "Level3", "Level4"]
            )
            if st.button("新增节点"):
                run_query(
                    f"MERGE (n:Knowledge:{level} {{name:$name}})",
                    {"name": name}
                )
                st.success("节点已创建")

        with st.expander("✏修改节点"):
            old = st.text_input("原节点名称")
            new = st.text_input("新节点名称")
            if st.button("修改节点名称"):
                run_query(
                    "MATCH (n {name:$old}) SET n.name=$new",
                    {"old": old, "new": new}
                )
                st.success("节点已修改")

        with st.expander("🗑 删除节点"):
            del_name = st.text_input("待删除节点名称")
            if st.button("删除节点"):
                run_query(
                    "MATCH (n {name:$name}) DETACH DELETE n",
                    {"name": del_name}
                )
                st.success("节点已删除")

    # -------------------------------
    # Tab 3：关系 CRUD
    # -------------------------------
    with tabs[2]:
        st.subheader("关系管理")

        with st.expander("新增关系", expanded=True):
            src = st.text_input("起始节点")
            rel = st.text_input("关系类型", value="HAS_SUBPOINT")
            tgt = st.text_input("目标节点")
            if st.button("创建关系"):
                run_query(
                    f"""
                    MATCH (a {{name:$src}}), (b {{name:$tgt}})
                    MERGE (a)-[:{rel}]->(b)
                    """,
                    {"src": src, "tgt": tgt}
                )
                st.success("关系已创建")

        with st.expander("🗑 删除关系"):
            src = st.text_input("起始节点（删除）", key="d_src")
            tgt = st.text_input("目标节点（删除）", key="d_tgt")
            rel = st.text_input("关系类型（删除）", key="d_rel")
            if st.button("删除关系"):
                run_query(
                    f"""
                    MATCH (a {{name:$src}})-[r:{rel}]->(b {{name:$tgt}})
                    DELETE r
                    """,
                    {"src": src, "tgt": tgt}
                )
                st.success("关系已删除")


# 入口
def main():
    knowledge_graph_page()


if __name__ == "__main__":
    main()