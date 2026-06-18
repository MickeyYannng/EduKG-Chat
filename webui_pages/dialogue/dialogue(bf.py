# import streamlit as st
# from pyvis.network import Network
# from webui_pages.utils import *
# from streamlit_chatbox import *
# from streamlit_modal import Modal
# from st_aggrid import AgGrid, JsCode
# from neo4j import GraphDatabase
# from streamlit import components as stc
# from datetime import datetime
# import os
# import re
# import time
# import textwrap
# from configs import (TEMPERATURE, HISTORY_LEN, PROMPT_TEMPLATES, LLM_MODELS,
#                      DEFAULT_KNOWLEDGE_BASE, DEFAULT_SEARCH_ENGINE, SUPPORT_AGENT_MODEL)
# from server.knowledge_base.utils import LOADER_DICT
# import uuid
# from typing import List, Dict
#
#
#
# chat_box = ChatBox(
#     assistant_avatar=os.path.join(
#         "img",
#         "chatchat_icon_blue_square_v2.png"
#     )
# )
#
# # 新
# # import pyaudio
# # import json
# # from vosk import Model, KaldiRecognizer
# # # vosk0.3.45	0.3.45
# # # 确保模型路径正确
# # model_path = r"D:\Model\vosk-model-cn-0.22"  # 替换为实际路径
# # model = Model(model_path)
# #
# # def get_voice_input():
# #     recognizer = KaldiRecognizer(model, 16000)
# #     mic = pyaudio.PyAudio()
# #     stream = mic.open(format=pyaudio.paInt16, channels=1, rate=16000, input=True, frames_per_buffer=8192)
# #     stream.start_stream()
# #
# #     while True:
# #         data = stream.read(4096)
# #         if recognizer.AcceptWaveform(data):
# #             result = recognizer.Result()
# #             break
# #
# #     result_dict = json.loads(result)
# #     text = result_dict.get("text", "")
# #
# #     return text
# # 新
#
# # 新 csv
# # 设置按钮并展示输入框
# def construct_graph():
#     # 创建按钮，点击后控制显示输入框
#     if st.button("构建图谱"):
#         st.session_state.show_input = True  # 设置显示输入框的状态为 True
#
#     # 判断输入框是否显示
#     if st.session_state.get("show_input", False):
#         # 模拟弹出框（文本输入框和确认按钮）
#         with st.expander("", expanded=True):  # 这里可以选择显示折叠框模拟弹出框
#             user_input = st.text_area("", height=100, placeholder="在此输入图谱构建内容...")
#
#             if st.button("确认"):
#                 if user_input.strip() == "":  # 判断输入是否为空
#                     st.error("输入为空，请输入有效内容！")
#                 else:
#                     build_graph_logic(user_input)
#                     st.session_state.show_input = False  # 隐藏输入框
#
# def build_graph_logic(input_text):
#     # # Neo4j 配置
#     NEO4J_URI = "bolt://localhost:7687"  # 默认地址
#     NEO4J_USERNAME = "neo4j"  # 用户名
#     NEO4J_PASSWORD = "neo4j"  # 修改为你的实际密码
#     # 指定保存路径
#     save_path = r"D:\Developer\neo4j-community-3.5.5-windows\neo4j-community-3.5.5\import\output.csv"
#     try:
#         # 将输入内容保存为 .csv 文件
#         with open(save_path, "w", encoding="utf-8-sig") as file:
#             file.write(input_text)
#         # st.success(f"文件已成功保存到：{save_path}")
#         # 自动执行 Neo4j 命令
#         try:
#             def run_neo4j_commands(uri, user, password):
#                 driver = GraphDatabase.driver(uri, auth=(user, password))
#                 # 第一部分：删除所有节点及其关系
#                 delete_query = """
#                                    MATCH (n)
#                                    DETACH DELETE n;
#                                    """
#                 # 第二部分：加载 CSV 并创建节点和关系
#                 load_and_create_query = """
#                            LOAD CSV WITH HEADERS FROM 'file:///output.csv' AS row
#                            WITH row
#                            WHERE row.`一级知识点` IS NOT NULL OR row.`二级知识点` IS NOT NULL OR row.`三级知识点` IS NOT NULL OR row.`四级知识点` IS NOT NULL
#
#                            // 处理第1层（一级知识点）
#                            MERGE (level1:Knowledge:Level1 {name: COALESCE(row.`一级知识点`, "")})
#                            WITH row, level1  // 传递数据到下一步
#
#                            // 处理第2层（二级知识点）
#                            WITH row, level1
#                            WHERE row.`二级知识点` IS NOT NULL
#                            MERGE (level2:Knowledge:Level2 {name: COALESCE(row.`二级知识点`, "")})
#                            WITH level1, level2, row  // 传递数据到下一步
#                            MERGE (level1)-[:HAS_SUBPOINT]->(level2)
#
#                            // 处理第3层（三级知识点）
#                            WITH row, level1, level2
#                            WHERE row.`三级知识点` IS NOT NULL
#                            MERGE (level3:Knowledge:Level3 {name: COALESCE(row.`三级知识点`, "")})
#                            WITH level1, level2, level3, row  // 传递数据到下一步
#                            MERGE (level2)-[:HAS_SUBPOINT]->(level3)
#
#                            // 处理第4层（四级知识点）
#                            WITH row, level1, level2, level3
#                            WHERE row.`四级知识点` IS NOT NULL
#                            MERGE (level4:Knowledge:Level4 {name: COALESCE(row.`四级知识点`, "")})
#                            WITH level1, level2, level3, level4, row  // 传递数据到下一步
#                            MERGE (level3)-[:HAS_SUBPOINT]->(level4)
#                            """
#
#                 # 执行第一部分：删除节点和关系
#                 with driver.session() as session:
#                     session.run(delete_query)
#
#                 # 执行第二部分：加载 CSV 并创建节点和关系
#                 with driver.session() as session:
#                     session.run(load_and_create_query)
#                 # st.success("Neo4j 数据已成功更新！")
#
#                 # 执行第三部分：
#                 # 使用 Pyvis 将图谱可视化
#                 net = Network(height="600px", width="100%", directed=True)
#                 # 定义不同层级的颜色
#                 level_colors = {
#                     "Level1": "#cc66ff",  # 三级知识点：柔和紫色
#                     "Level2": "#66cc66",  # 二级知识点：柔和绿色
#                     "Level3": "#4db8ff",  # 一级知识点：清新蓝色
#                     "Level4": "#ffb3d9"  # 四级知识点：淡粉色
#                 }
#                 # 获取所有节点和关系
#                 with driver.session() as session:
#                     # 查询所有节点
#                     result_nodes = session.run("MATCH (n) RETURN n")
#                     for record in result_nodes:
#                         node = record["n"]
#                         node_id = node.id
#                         # 获取节点的名称
#                         node_name = node.get("name", str(node_id))
#                         # 获取节点的标签（层级）
#                         node_labels = node.labels
#                         node_color = "gray"  # 默认颜色
#                         for label in node_labels:
#                             if label in level_colors:
#                                 node_color = level_colors[label]
#                         # 添加节点，并指定颜色
#                         net.add_node(node_id, label=node_name, color=node_color)
#
#                     # 查询所有关系
#                     result_edges = session.run("MATCH (n)-[r]->(m) RETURN n, r, m")
#                     for record in result_edges:
#                         source_node = record["n"]
#                         target_node = record["m"]
#                         source_node_id = source_node.id
#                         target_node_id = target_node.id
#                         net.add_edge(source_node_id, target_node_id)
#
#                 html_path = "graph.html"
#                 net.save_graph(html_path)  # 保存为 HTML 文件
#                 # st.success("图谱已成功生成！")
#
#                 # 通过下载按钮弹出 HTML 文件
#                 with open(html_path, "r", encoding="gbk") as file:
#                     html_content = file.read()
#                     st.download_button(
#                         label="查看图谱",
#                         data=html_content,
#                         file_name="graph.html",
#                         mime="text/html"
#                     )
#                 # 预览
#                 with open("graph.html", "r", encoding="gbk") as file:
#                     html_content = file.read()
#                     st.components.v1.html(html_content, height=600)
#
#                 driver.close()
#             # 调用执行函数
#             run_neo4j_commands(NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD)
#         except Exception as e:
#             st.error(f"执行 Neo4j 命令时出错：{str(e)}")
#
#     except Exception as e:
#         st.error(f"文件保存失败：{str(e)}")
# # 新 csv
#
#
# def get_messages_history(history_len: int, content_in_expander: bool = False) -> List[Dict]:
#     '''
#     返回消息历史。
#     content_in_expander控制是否返回expander元素中的内容，一般导出的时候可以选上，传入LLM的history不需要
#     '''
#
#     def filter(msg):
#         content = [x for x in msg["elements"] if x._output_method in ["markdown", "text"]]
#         if not content_in_expander:
#             content = [x for x in content if not x._in_expander]
#         content = [x.content for x in content]
#
#         return {
#             "role": msg["role"],
#             "content": "\n\n".join(content),
#         }
#
#     return chat_box.filter_history(history_len=history_len, filter=filter)
#
# @st.cache_data
# def upload_temp_docs(files, _api: ApiRequest) -> str:
#     '''
#     将文件上传到临时目录，用于文件对话
#     返回临时向量库ID
#     '''
#     return _api.upload_temp_docs(files).get("data", {}).get("id")
#
#
# def parse_command(text: str, modal: Modal) -> bool:
#     '''
#     检查用户是否输入了自定义命令，当前支持：
#     /new {session_name}。如果未提供名称，默认为“会话X”
#     /del {session_name}。如果未提供名称，在会话数量>1的情况下，删除当前会话。
#     /clear {session_name}。如果未提供名称，默认清除当前会话
#     /help。查看命令帮助
#     返回值：输入的是命令返回True，否则返回False
#     '''
#     if m := re.match(r"/([^\s]+)\s*(.*)", text):
#         cmd, name = m.groups()
#         name = name.strip()
#         conv_names = chat_box.get_chat_names()
#         if cmd == "help":
#             modal.open()
#         elif cmd == "new":
#             if not name:
#                 i = 1
#                 while True:
#                     name = f"会话{i}"
#                     if name not in conv_names:
#                         break
#                     i += 1
#             if name in st.session_state["conversation_ids"]:
#                 st.error(f"该会话名称 “{name}” 已存在")
#                 time.sleep(1)
#             else:
#                 st.session_state["conversation_ids"][name] = uuid.uuid4().hex
#                 st.session_state["cur_conv_name"] = name
#         elif cmd == "del":
#             name = name or st.session_state.get("cur_conv_name")
#             if len(conv_names) == 1:
#                 st.error("这是最后一个会话，无法删除")
#                 time.sleep(1)
#             elif not name or name not in st.session_state["conversation_ids"]:
#                 st.error(f"无效的会话名称：“{name}”")
#                 time.sleep(1)
#             else:
#                 st.session_state["conversation_ids"].pop(name, None)
#                 chat_box.del_chat_name(name)
#                 st.session_state["cur_conv_name"] = ""
#         elif cmd == "clear":
#             chat_box.reset_history(name=name or None)
#         return True
#     return False
#
#
# def dialogue_page(api: ApiRequest, is_lite: bool = False):
#     st.session_state.setdefault("conversation_ids", {})
#     st.session_state["conversation_ids"].setdefault(chat_box.cur_chat_name, uuid.uuid4().hex)
#     st.session_state.setdefault("file_chat_id", None)
#     default_model = api.get_default_llm_model()[0]
#
#     if not chat_box.chat_inited:
#         st.toast(
#             f"欢迎使用 [`EduGraph`](https://chatglm.cn/main/gdetail/66a7903a0aa4c9198a3d65a8?is_share=1&share_by=652657e5a6e76adbd01667df&share_from=pc&lang=zh) ! \n\n"
#             f"当前运行的模型`{default_model}`, 您可以开始提问了."
#         )
#         chat_box.init_session()
#
#     # 弹出自定义命令帮助信息
#     modal = Modal("自定义命令", key="cmd_help", max_width="500")
#     if modal.is_open():
#         with modal.container():
#             cmds = [x for x in parse_command.__doc__.split("\n") if x.strip().startswith("/")]
#             st.write("\n\n".join(cmds))
#
#     with st.sidebar:
#         # 多会话
#         conv_names = list(st.session_state["conversation_ids"].keys())
#         index = 0
#         if st.session_state.get("cur_conv_name") in conv_names:
#             index = conv_names.index(st.session_state.get("cur_conv_name"))
#         conversation_name = st.selectbox("💬当前会话：", conv_names, index=index)
#         chat_box.use_chat_name(conversation_name)
#         conversation_id = st.session_state["conversation_ids"][conversation_name]
#
#         def on_mode_change():
#             mode = st.session_state.dialogue_mode
#             text = f"已切换到 {mode} 模式。"
#             if mode == "知识库问答":
#                 cur_kb = st.session_state.get("selected_kb")
#                 if cur_kb:
#                     text = f"{text} 当前知识库： `{cur_kb}`。"
#             st.toast(text)
#
#         # dialogue_modes = ["LLM 对话",
#         #                   "知识库问答",
#         #                   "文件对话",
#         #                   "搜索引擎问答",
#         #                   "自定义Agent问答",
#         #                   ]
#         dialogue_modes = ["LLM 对话",
#                           "知识库问答",
#                           "图谱增强对话",
#                           ]
#         dialogue_mode = st.selectbox("🤖对话模式：",
#                                      dialogue_modes,
#                                      index=0,
#                                      on_change=on_mode_change,
#                                      key="dialogue_mode",
#                                      )
#
#         def on_llm_change():
#             if llm_model:
#                 config = api.get_model_config(llm_model)
#                 if not config.get("online_api"):  # 只有本地model_worker可以切换模型
#                     st.session_state["prev_llm_model"] = llm_model
#                 st.session_state["cur_llm_model"] = st.session_state.llm_model
#
#         def llm_model_format_func(x):
#             if x in running_models:
#                 return f"{x} (Running)"
#             return x
#
#         running_models = list(api.list_running_models())
#         available_models = []
#         config_models = api.list_config_models()
#         if not is_lite:
#             for k, v in config_models.get("local", {}).items():
#                 if (v.get("model_path_exists")
#                         and k not in running_models):
#                     available_models.append(k)
#         for k, v in config_models.get("online", {}).items():
#             if not v.get("provider") and k not in running_models and k in LLM_MODELS:
#                 available_models.append(k)
#         llm_models = running_models + available_models
#         cur_llm_model = st.session_state.get("cur_llm_model", default_model)
#         if cur_llm_model in llm_models:
#             index = llm_models.index(cur_llm_model)
#         else:
#             index = 0
#         llm_model = st.selectbox("🧩选择LLM模型：",
#                                  llm_models,
#                                  index,
#                                  format_func=llm_model_format_func,
#                                  on_change=on_llm_change,
#                                  key="llm_model",
#                                  )
#         if (st.session_state.get("prev_llm_model") != llm_model
#                 and not is_lite
#                 and not llm_model in config_models.get("online", {})
#                 and not llm_model in config_models.get("langchain", {})
#                 and llm_model not in running_models):
#             with st.spinner(f"正在加载模型： {llm_model}，请勿进行操作或刷新页面"):
#                 prev_model = st.session_state.get("prev_llm_model")
#                 r = api.change_llm_model(prev_model, llm_model)
#                 if msg := check_error_msg(r):
#                     st.error(msg)
#                 elif msg := check_success_msg(r):
#                     st.success(msg)
#                     st.session_state["prev_llm_model"] = llm_model
#
#         index_prompt = {
#             "LLM 对话": "llm_chat",
#             "自定义Agent问答": "agent_chat",
#             "搜索引擎问答": "search_engine_chat",
#             "知识库问答": "knowledge_base_chat",
#             "文件对话": "knowledge_base_chat",
#         }
#         prompt_templates_kb_list = list(PROMPT_TEMPLATES[index_prompt[dialogue_mode]].keys())
#         prompt_template_name = prompt_templates_kb_list[0]
#         if "prompt_template_select" not in st.session_state:
#             st.session_state.prompt_template_select = prompt_templates_kb_list[0]
#
#         def prompt_change():
#             text = f"已切换为 {prompt_template_name} 模板。"
#             st.toast(text)
#
#         prompt_template_select = st.selectbox(
#             "💡选择提示词模板：",
#             prompt_templates_kb_list,
#             index=0,
#             on_change=prompt_change,
#             key="prompt_template_select",
#         )
#         prompt_template_name = st.session_state.prompt_template_select
#         temperature = st.slider("🔥回复热度：", 0.0, 2.0, TEMPERATURE, 0.05)
#         history_len = st.number_input("⏳历史对话轮数：", 0, 20, HISTORY_LEN)
#
#         def on_kb_change():
#             st.toast(f"已加载知识库： {st.session_state.selected_kb}")
#
#         if dialogue_mode == "知识库问答":
#             with st.expander("知识库配置", True):
#                 kb_list = api.list_knowledge_bases()
#                 index = 0
#                 if DEFAULT_KNOWLEDGE_BASE in kb_list:
#                     index = kb_list.index(DEFAULT_KNOWLEDGE_BASE)
#                 selected_kb = st.selectbox(
#                     "请选择知识库：",
#                     kb_list,
#                     index=index,
#                     on_change=on_kb_change,
#                     key="selected_kb",
#                 )
#                 kb_top_k = st.number_input("匹配知识条数：", 1, 20, VECTOR_SEARCH_TOP_K)
#
#                 ## Bge 模型会超过1
#                 score_threshold = st.slider("知识匹配分数阈值：", 0.0, 2.0, float(SCORE_THRESHOLD), 0.01)
#         elif dialogue_mode == "文件对话":
#             with st.expander("文件对话配置", True):
#                 files = st.file_uploader("上传知识文件：",
#                                          [i for ls in LOADER_DICT.values() for i in ls],
#                                          accept_multiple_files=True,
#                                          )
#                 kb_top_k = st.number_input("匹配知识条数：", 1, 20, VECTOR_SEARCH_TOP_K)
#
#                 ## Bge 模型会超过1
#                 score_threshold = st.slider("知识匹配分数阈值：", 0.0, 2.0, float(SCORE_THRESHOLD), 0.01)
#                 if st.button("开始上传", disabled=len(files) == 0):
#                     st.session_state["file_chat_id"] = upload_temp_docs(files, api)
#         elif dialogue_mode == "搜索引擎问答":
#             search_engine_list = api.list_search_engines()
#             if DEFAULT_SEARCH_ENGINE in search_engine_list:
#                 index = search_engine_list.index(DEFAULT_SEARCH_ENGINE)
#             else:
#                 index = search_engine_list.index("duckduckgo") if "duckduckgo" in search_engine_list else 0
#             with st.expander("搜索引擎配置", True):
#                 search_engine = st.selectbox(
#                     label="请选择搜索引擎",
#                     options=search_engine_list,
#                     index=index,
#                 )
#                 se_top_k = st.number_input("匹配搜索结果条数：", 1, 20, SEARCH_ENGINE_TOP_K)
#
#     # Display chat messages from history on app rerun
#     chat_box.output_messages()
#
#     chat_input_placeholder = "请输入对话内容，换行请使用Shift+Enter。"
#
#     # 新
#     # 添加语音录音按钮
#     # if st.button("音频识别"):
#     #     with st.spinner("请发言..."):
#     #         text = get_voice_input()
#     #         if text:
#     #             chat_input_placeholder =text
#     #         else:
#     #             st.error("未能识别到有效的语音输入")
#     # 新
#
#     # 新 csv
#     construct_graph()
#     # 新 csv
#
#     def on_feedback(
#             feedback,
#             message_id: str = "",
#             history_index: int = -1,
#     ):
#         reason = feedback["text"]
#         score_int = chat_box.set_feedback(feedback=feedback, history_index=history_index)
#         api.chat_feedback(message_id=message_id,
#                           score=score_int,
#                           reason=reason)
#         st.session_state["need_rerun"] = True
#
#     feedback_kwargs = {
#         "feedback_type": "thumbs",
#         "optional_text_label": "欢迎反馈您打分的理由",
#     }
#
#     # 检查是否有输入内容
#     if prompt := st.chat_input(chat_input_placeholder, key="prompt"):
#         if parse_command(text=prompt, modal=modal):  # 用户输入自定义命令
#             st.rerun()
#         else:
#             history = get_messages_history(history_len)
#             chat_box.user_say(prompt)
#             if dialogue_mode == "LLM 对话":
#                 chat_box.ai_say("正在思考...")
#                 text = ""
#                 message_id = ""
#                 # 调用 API 进行对话生成
#                 r = api.chat_chat(prompt,
#                                   history=history,
#                                   conversation_id=conversation_id,
#                                   model=llm_model,
#                                   prompt_name=prompt_template_name,
#                                   temperature=temperature)
#                 for t in r:
#                     if error_msg := check_error_msg(t):  # check whether error occured
#                         st.error(error_msg)
#                         break
#                     text += t.get("text", "")
#                     chat_box.update_msg(text)
#                     message_id = t.get("message_id", "")
#
#                 metadata = {
#                     "message_id": message_id,
#                 }
#                 chat_box.update_msg(text, streaming=False, metadata=metadata)  # 更新最终的字符串，去除光标
#                 chat_box.show_feedback(**feedback_kwargs,
#                                        key=message_id,
#                                        on_submit=on_feedback,
#                                        kwargs={"message_id": message_id, "history_index": len(chat_box.history) - 1})
#
#             elif dialogue_mode == "自定义Agent问答":
#                 if not any(agent in llm_model for agent in SUPPORT_AGENT_MODEL):
#                     chat_box.ai_say([
#                         f"正在思考... \n\n <span style='color:red'>该模型并没有进行Agent对齐，请更换支持Agent的模型获得更好的体验！</span>\n\n\n",
#                         Markdown("...", in_expander=True, title="思考过程", state="complete"),
#
#                     ])
#                 else:
#                     chat_box.ai_say([
#                         f"正在思考...",
#                         Markdown("...", in_expander=True, title="思考过程", state="complete"),
#
#                     ])
#                 text = ""
#                 ans = ""
#                 for d in api.agent_chat(prompt,
#                                         history=history,
#                                         model=llm_model,
#                                         prompt_name=prompt_template_name,
#                                         temperature=temperature,
#                                         ):
#                     try:
#                         d = json.loads(d)
#                     except:
#                         pass
#                     if error_msg := check_error_msg(d):  # check whether error occured
#                         st.error(error_msg)
#                     if chunk := d.get("answer"):
#                         text += chunk
#                         chat_box.update_msg(text, element_index=1)
#                     if chunk := d.get("final_answer"):
#                         ans += chunk
#                         chat_box.update_msg(ans, element_index=0)
#                     if chunk := d.get("tools"):
#                         text += "\n\n".join(d.get("tools", []))
#                         chat_box.update_msg(text, element_index=1)
#                 chat_box.update_msg(ans, element_index=0, streaming=False)
#                 chat_box.update_msg(text, element_index=1, streaming=False)
#             elif dialogue_mode == "知识库问答":
#                 chat_box.ai_say([
#                     f"正在查询知识库 `{selected_kb}` ...",
#                     Markdown("...", in_expander=True, title="知识库匹配结果", state="complete"),
#                 ])
#                 text = ""
#                 for d in api.knowledge_base_chat(prompt,
#                                                  knowledge_base_name=selected_kb,
#                                                  top_k=kb_top_k,
#                                                  score_threshold=score_threshold,
#                                                  history=history,
#                                                  model=llm_model,
#                                                  prompt_name=prompt_template_name,
#                                                  temperature=temperature):
#                     if error_msg := check_error_msg(d):  # check whether error occured
#                         st.error(error_msg)
#                     elif chunk := d.get("answer"):
#                         text += chunk
#                         chat_box.update_msg(text, element_index=0)
#                     # 新2
#                     # elif docs := d.get("docs"):  # 提取知识库文档内容
#                     #     docs_text = "\n\n".join(docs)
#                     #     chat_box.update_msg(docs_text, element_index=1)
#                     # 新2
#                 chat_box.update_msg(text, element_index=0, streaming=False)
#                 chat_box.update_msg("\n\n".join(d.get("docs", [])), element_index=1, streaming=False)
#
#             # 新2
#             #     # 构建知识图谱按钮
#             #     if st.button("构建知识图谱"):
#             #         # 保存数据到 session_state
#             #         st.session_state['knowledge_graph_data'] = docs_text
#             #         # # 设置跳转到 knowledge_graph 页面
#             #         # st.experimental_set_query_params(page="knowledge_graph")
#             #         st.rerun()
#             # 新2
#             elif dialogue_mode == "文件对话":
#                 if st.session_state["file_chat_id"] is None:
#                     st.error("请先上传文件再进行对话")
#                     st.stop()
#                 chat_box.ai_say([
#                     f"正在查询文件 `{st.session_state['file_chat_id']}` ...",
#                     Markdown("...", in_expander=True, title="文件匹配结果", state="complete"),
#                 ])
#                 text = ""
#                 for d in api.file_chat(prompt,
#                                        knowledge_id=st.session_state["file_chat_id"],
#                                        top_k=kb_top_k,
#                                        score_threshold=score_threshold,
#                                        history=history,
#                                        model=llm_model,
#                                        prompt_name=prompt_template_name,
#                                        temperature=temperature):
#                     if error_msg := check_error_msg(d):  # check whether error occured
#                         st.error(error_msg)
#                     elif chunk := d.get("answer"):
#                         text += chunk
#                         chat_box.update_msg(text, element_index=0)
#                 chat_box.update_msg(text, element_index=0, streaming=False)
#                 chat_box.update_msg("\n\n".join(d.get("docs", [])), element_index=1, streaming=False)
#             elif dialogue_mode == "搜索引擎问答":
#                 chat_box.ai_say([
#                     f"正在执行 `{search_engine}` 搜索...",
#                     Markdown("...", in_expander=True, title="网络搜索结果", state="complete"),
#                 ])
#                 text = ""
#                 for d in api.search_engine_chat(prompt,
#                                                 search_engine_name=search_engine,
#                                                 top_k=se_top_k,
#                                                 history=history,
#                                                 model=llm_model,
#                                                 prompt_name=prompt_template_name,
#                                                 temperature=temperature,
#                                                 split_result=se_top_k > 1):
#                     if error_msg := check_error_msg(d):  # check whether error occured
#                         st.error(error_msg)
#                     elif chunk := d.get("answer"):
#                         text += chunk
#                         chat_box.update_msg(text, element_index=0)
#                 chat_box.update_msg(text, element_index=0, streaming=False)
#                 chat_box.update_msg("\n\n".join(d.get("docs", [])), element_index=1, streaming=False)
#
#     if st.session_state.get("need_rerun"):
#         st.session_state["need_rerun"] = False
#         st.rerun()
#
#     now = datetime.now()
#     with st.sidebar:
#
#         cols = st.columns(2)
#         export_btn = cols[0]
#         if cols[1].button(
#                 "清空对话",
#                 use_container_width=True,
#         ):
#             chat_box.reset_history()
#             st.rerun()
#
#     export_btn.download_button(
#         "导出记录",
#         "".join(chat_box.export2md()),
#         file_name=f"{now:%Y-%m-%d %H.%M}_对话记录.md",
#         mime="text/markdown",
#         use_container_width=True,
#     )