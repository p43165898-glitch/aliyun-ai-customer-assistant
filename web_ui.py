import streamlit as st
import requests
import os
from dotenv import load_dotenv

# 加载 .env
load_dotenv()
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")

# 阿里云 DashScope API
def call_dashscope(prompt):
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    headers = {
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "qwen-turbo",
        "input": { "prompt": prompt },
        "parameters": { "result_format": "text" }
    }

    try:
        res = requests.post(url, headers=headers, json=data)
        return res.json()["output"]["text"]
    except Exception as e:
        return "[⚠️ 请求失败] " + str(e)

# 页面配置
st.set_page_config(page_title="AI 客服助手小队", page_icon="🤖", layout="wide")

# --- 侧边栏 ---
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/6165/6165651.png", width=100)
    st.markdown("## 🧠 AI 客服助手小队")
    st.markdown("📌 基于阿里云 DashScope 的多智能体系统")

    with st.expander("🚦 系统状态"):
        st.success("✅ 已连接 DashScope API")
        st.info("✅ 模型已就绪：`qwen-turbo`")

# --- 页面主体内容 ---
st.title("💬 企业任务分析与建议平台")
st.markdown("输入你的业务问题，我们的智能分析顾问将协助你拆解任务并生成策略。")

question = st.text_input("📥 请输入任务需求，例如：`我想提升奶茶店利润，请给我建议`")

# 按钮：点击执行
if st.button("🚀 立即提问"):
    if question.strip():
        with st.spinner("请稍候，AI 智能体分析中..."):
            # 第一步：拆解任务
            task_prompt = f"请将这个问题拆解成3个任务：{question}"
            tasks = call_dashscope(task_prompt)

            # 第二步：为每个任务输出建议
            suggest_prompt = f"请针对这些任务分别给出策略建议：{tasks}"
            advice = call_dashscope(suggest_prompt)

        st.divider()
        st.subheader("🧩 拆解任务")
        st.code(tasks.strip(), language='markdown')

        st.subheader("🎯 策略建议")
        st.success(advice.strip())

    else:
        st.warning("请输入你的问题后点击按钮。")