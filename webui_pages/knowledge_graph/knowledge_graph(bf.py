# # webui_pages/knowledge_graph.py
# import streamlit as st
# from st_aggrid import AgGrid, JsCode
# # import webbrowser
# # import json
# # import chardet
# # import networkx as nx
# from pyvis.network import Network
# # import os
# from neo4j import GraphDatabase
# import pandas as pd  # 导入Pandas库
#
# cell_renderer = JsCode("""function(params) {if(params.value==true){return '✓'}else{return '×'}}""")
#
# def knowledge_graph_page(api, is_lite):
#
#     # # Neo4j 配置
#     NEO4J_URI = "bolt://localhost:7687"  # 默认地址
#     NEO4J_USERNAME = "neo4j"  # 用户名
#     NEO4J_PASSWORD = "neo4j"  # 修改为你的实际密码
#     # 大文本框
#     user_input = st.text_area("请输入初始文本：", height=300)
#
#     # 点击按钮事件
#     if st.button("确认"):
#         if not user_input.strip():
#             st.warning("请输入内容后再点击确认！")
#         else:
#             # 指定保存路径
#             save_path = r"D:\Developer\neo4j-community-3.5.5-windows\neo4j-community-3.5.5\import\output.csv"
#             try:
#                 # 将输入内容保存为 .csv 文件
#                 with open(save_path, "w", encoding="utf-8-sig") as file:
#                     file.write(user_input)
#                 st.success(f"文件已成功保存到：{save_path}")
#                 # 自动执行 Neo4j 命令
#                 try:
#                     def run_neo4j_commands(uri, user, password):
#                         driver = GraphDatabase.driver(uri, auth=(user, password))
#                         # 第一部分：删除所有节点及其关系
#                         delete_query = """
#                                            MATCH (n)
#                                            DETACH DELETE n;
#                                            """
#                         # 第二部分：加载 CSV 并创建节点和关系
#                         load_and_create_query = """
#                                    LOAD CSV WITH HEADERS FROM 'file:///output.csv' AS row
#                                    WITH row
#                                    WHERE row.`一级知识点` IS NOT NULL OR row.`二级知识点` IS NOT NULL OR row.`三级知识点` IS NOT NULL OR row.`四级知识点` IS NOT NULL
#
#                                    // 处理第1层（一级知识点）
#                                    MERGE (level1:Knowledge:Level1 {name: COALESCE(row.`一级知识点`, "")})
#                                    WITH row, level1  // 传递数据到下一步
#
#                                    // 处理第2层（二级知识点）
#                                    WITH row, level1
#                                    WHERE row.`二级知识点` IS NOT NULL
#                                    MERGE (level2:Knowledge:Level2 {name: COALESCE(row.`二级知识点`, "")})
#                                    WITH level1, level2, row  // 传递数据到下一步
#                                    MERGE (level1)-[:HAS_SUBPOINT]->(level2)
#
#                                    // 处理第3层（三级知识点）
#                                    WITH row, level1, level2
#                                    WHERE row.`三级知识点` IS NOT NULL
#                                    MERGE (level3:Knowledge:Level3 {name: COALESCE(row.`三级知识点`, "")})
#                                    WITH level1, level2, level3, row  // 传递数据到下一步
#                                    MERGE (level2)-[:HAS_SUBPOINT]->(level3)
#
#                                    // 处理第4层（四级知识点）
#                                    WITH row, level1, level2, level3
#                                    WHERE row.`四级知识点` IS NOT NULL
#                                    MERGE (level4:Knowledge:Level4 {name: COALESCE(row.`四级知识点`, "")})
#                                    WITH level1, level2, level3, level4, row  // 传递数据到下一步
#                                    MERGE (level3)-[:HAS_SUBPOINT]->(level4)
#                                    """
#
#                         # 执行第一部分：删除节点和关系
#                         with driver.session() as session:
#                             session.run(delete_query)
#
#                         # 执行第二部分：加载 CSV 并创建节点和关系
#                         with driver.session() as session:
#                             session.run(load_and_create_query)
#                         st.success("Neo4j 数据已成功更新！")
#
#                         # 执行第三部分：
#                         # 使用 Pyvis 将图谱可视化
#                         net = Network(height="600px", width="100%", directed=True)
#                         # 定义不同层级的颜色
#                         level_colors = {
#                             "Level1": "#cc66ff",  # 三级知识点：柔和紫色
#                             "Level2": "#66cc66",  # 二级知识点：柔和绿色
#                             "Level3": "#4db8ff",  # 一级知识点：清新蓝色
#                             "Level4": "#ffb3d9"  # 四级知识点：淡粉色
#                         }
#                         # 获取所有节点和关系
#                         with driver.session() as session:
#                             # 查询所有节点
#                             result_nodes = session.run("MATCH (n) RETURN n")
#                             for record in result_nodes:
#                                 node = record["n"]
#                                 node_id = node.id
#                                 # 获取节点的名称
#                                 node_name = node.get("name", str(node_id))
#                                 # 获取节点的标签（层级）
#                                 node_labels = node.labels
#                                 node_color = "gray"  # 默认颜色
#                                 for label in node_labels:
#                                     if label in level_colors:
#                                         node_color = level_colors[label]
#                                 # 添加节点，并指定颜色
#                                 net.add_node(node_id, label=node_name, color=node_color)
#
#                             # 查询所有关系
#                             result_edges = session.run("MATCH (n)-[r]->(m) RETURN n, r, m")
#                             for record in result_edges:
#                                 source_node = record["n"]
#                                 target_node = record["m"]
#                                 source_node_id = source_node.id
#                                 target_node_id = target_node.id
#                                 net.add_edge(source_node_id, target_node_id)
#
#                         html_path = "graph.html"
#                         net.save_graph(html_path)  # 保存为 HTML 文件
#                         st.success("图谱已成功生成！")
#
#                         # 通过下载按钮弹出 HTML 文件
#                         with open(html_path, "r", encoding="gbk") as file:
#                             html_content = file.read()
#                             st.download_button(
#                                 label="查看图谱",
#                                 data=html_content,
#                                 file_name="graph.html",
#                                 mime="text/html"
#                             )
#
#
#                         # 预览
#                         with open("graph.html", "r", encoding="gbk") as file:
#                             html_content = file.read()
#                             st.components.v1.html(html_content, height=600)
#
#                         driver.close()
#
#                     # 调用执行函数
#                     run_neo4j_commands(NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD)
#
#                 except Exception as e:
#                     st.error(f"执行 Neo4j 命令时出错：{str(e)}")
#
#             except Exception as e:
#                 st.error(f"文件保存失败：{str(e)}")
#
#
#     # 侧边栏
#     with st.sidebar:
#         graph_modes = ["知识图谱", "问题图谱", "目标图谱"]
#         # 处理模式选择后的逻辑
#         def on_graph_mode_change():
#             st.toast(f"已切换到 {st.session_state.graph_mode} 模式。")
#
#         selected_mode = st.selectbox("请选择图谱模式：",
#                                      graph_modes,
#                                      index=0,
#                                      on_change=on_graph_mode_change,
#                                      key="graph_mode")
#         # 根据选择的模式显示对应的标记
#         if selected_mode == "知识图谱":
#             st.info("当前选择了知识图谱模式")
#         elif selected_mode == "问题图谱":
#             st.info("当前选择了问题图谱模式")
#         elif selected_mode == "目标图谱":
#             st.info("当前选择了目标图谱模式")
#
#
# # 示例数据
# def main():
#     knowledge_graph_page(None, None)
#
# if __name__ == "__main__":
#     main()