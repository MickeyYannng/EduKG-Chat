# import os
# import json
# import pyaudio
# from vosk import Model, KaldiRecognizer
#
#
# def get_voice_input():
#     # 确保模型路径正确
#     model_path = r"D:\Model\vosk-model-cn-0.22"  # 确保使用原始字符串或双反斜杠
#     if not os.path.exists(model_path):
#         print("请下载 Vosk 模型并放置在指定目录。")
#         return None
#
#     model = Model(model_path)
#
#     # 初始化音频输入
#     recognizer = KaldiRecognizer(model, 16000)
#     mic = pyaudio.PyAudio()
#     stream = mic.open(format=pyaudio.paInt16, channels=1, rate=16000, input=True, frames_per_buffer=8192)
#     stream.start_stream()
#
#     print("请开始说话...")
#
#     while True:
#         data = stream.read(4096)
#         if recognizer.AcceptWaveform(data):
#             result = recognizer.Result()
#             break
#
#     # 解析结果
#     result_dict = json.loads(result)
#     text = result_dict.get("text", "")
#
#     return text
#
#
# # 调用语音输入函数
# if __name__ == "__main__":
#     text = get_voice_input()
#     if text:
#         print(f"识别结果: {text}")
#     else:
#         print("没有识别到有效的语音输入")
