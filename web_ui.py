# web_ui.py —— AI 客服助手小队 Web 界面（阿里云 DashScope 版）
# 特性：
#   - 左侧系统状态 + 场景选择 + 提问次数
#   - 右侧卡片式布局，大号输入框 + 红色按钮 + 绿色回答框 + 蓝色拆解框
#   - 支持历史记录，便于演示「多轮协作」

import os
import time
from datetime import datetime
from typing import Tuple

import requests
import streamlit as st
from dotenv import load_dotenv


# ================= 1. 初始化阿里云 DashScope =================

def init_dashscope():
    """
    初始化 DashScope：
    - 本地：从 .env 读取
    - 线上（Streamlit Cloud）：从 st.secrets 读取
    不再用 @st.cache_resource，避免第一次读取为空后一直被缓存。
    """
    # 1. 本地环境：从 .env 读
    load_dotenv()
    api_key = os.getenv("DASHSCOPE_API_KEY")
    model = os.getenv("QWEN_MODEL", "qwen-turbo")

    # 2. 线上环境：从 st.secrets 读（本地没有 secrets 会报错，这里捕获）
    try:
        secrets = st.secrets  # 在有 secrets 的环境里，这里是一个类似字典的对象
        if "DASHSCOPE_API_KEY" in secrets:
            api_key = secrets["DASHSCOPE_API_KEY"]
        if "QWEN_MODEL" in secrets:
            model = secrets["QWEN_MODEL"]
    except Exception:
        # 本地没有 secrets.toml，会抛 StreamlitSecretNotFoundError，这里忽略
        pass

    return api_key, model
API_KEY, MODEL = init_dashscope()


# ================= 2. 调用阿里云通义千问 =================

def call_qwen(prompt: str) -> Tuple[str, float]:
    """调用阿里云 DashScope 通义千问，返回 (文本结果, 耗时秒数)"""
    if not API_KEY:
        return "❌ 未找到 DASHSCOPE_API_KEY，请在 .env 或 secrets 中配置。", 0.0

    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    data = {
        "model": MODEL,
        "input": {
            "prompt": prompt
        },
        "parameters": {
            "result_format": "text"
        }
    }

    start = time.time()
    try:
        resp = requests.post(url, headers=headers, json=data, timeout=60)
    except Exception as e:
        return f"❌ [DashScope 请求异常] {e}", time.time() - start

    if resp.status_code != 200:
        return f"❌ [DashScope HTTP {resp.status_code}] {resp.text}", time.time() - start

    try:
        js = resp.json()
        text = js["output"]["text"]
    except Exception:
        return f"❌ [DashScope 返回格式无法解析] {resp.text}", time.time() - start

    return text, time.time() - start


# ================= 3. 多角色 Prompt =================

def run_task_breaker(question: str, scene: str) -> Tuple[str, float]:
    """角色 1：任务拆解员"""
    scene_prefix = f"【业务场景：{scene}】\n" if scene != "通用" else ""
    prompt = f"""
{scene_prefix}
你是“任务拆解员”，擅长理解客户需求并拆解成具体子任务。

客户的问题是：
{question}

请你完成以下工作：
1. 用 1~2 句话用你自己的话复述客户的真实需求。
2. 把整个需求拆解为 3~5 个明确的子任务（用 Markdown 列表）。
3. 每个子任务标注目标说明。

请用简体中文回答。
"""
    return call_qwen(prompt)


def run_advisor(question: str, broken_tasks: str, scene: str) -> Tuple[str, float]:
    """角色 2：建议顾问"""
    scene_prefix = f"【业务场景：{scene}】\n" if scene != "通用" else ""
    prompt = f"""
{scene_prefix}
你是“建议顾问”，需要在任务拆解的基础上给出可执行的改进建议。

客户的问题：
{question}

任务拆解结果：
{broken_tasks}

请你完成以下工作：
1. 针对每个子任务给出 1~2 条具体建议，可以从成本、效率、体验等角度考虑。
2. 建议要尽量落地、可操作，不要只说空话。
3. 用 Markdown 列表输出。

请用简体中文回答。
"""
    return call_qwen(prompt)


# ================= 4. Streamlit 页面配置与样式 =================

st.set_page_config(
    page_title="AI 客服助手小队",
    page_icon="🤖",
    layout="wide"
)

# 自定义 CSS
st.markdown("""
<style>
.stApp {
    background-color: #f5f7fb;
}

/* 主卡片 */
.main-card {
    background-color: #ffffff;
    padding: 24px 32px;
    border-radius: 12px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.08);
}

/* 标题 */
.title-emoji {
    font-size: 36px;
    margin-right: 12px;
}
.title-text {
    font-size: 28px;
    font-weight: 700;
}

/* 左侧状态卡片 */
.status-card {
    background-color: #ecfdf3;
    border-radius: 10px;
    padding: 16px 18px;
    border: 1px solid #bbf7d0;
    font-size: 14px;
}

/* 红色按钮 */
.stButton>button {
    background-color: #f97373;
    color: white;
    border-radius: 8px;
    padding: 0.3rem 1.0rem;
    border: none;
    font-weight: 600;
}
.stButton>button:hover {
    background-color: #f43f5e;
}

/* 回答卡片 */
.answer-box {
    background-color: #e8f5e9;
    border-left: 4px solid #22c55e;
    padding: 16px 20px;
    border-radius: 8px;
    font-size: 15px;
    line-height: 1.6;
}

/* 任务拆解卡片 */
.task-box {
    background-color: #e0f2fe;
    border-left: 4px solid #3b82f6;
    padding: 14px 18px;
    border-radius: 8px;
    font-size: 14px;
    line-height: 1.6;
}
</style>
""", unsafe_allow_html=True)


# ================= 5. 左侧系统状态栏 =================

if "history" not in st.session_state:
    st.session_state["history"] = []

with st.sidebar:
    st.markdown("### ✅ 系统状态")
    if API_KEY:
        st.markdown(
            f"""
            <div class="status-card">
                <b>阿里云 DashScope 已连接</b><br/>
                使用模型：<code>{MODEL}</code><br/>
                本地/Secrets 已配置密钥
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        st.error("未检测到 DASHSCOPE_API_KEY，请在 .env 或 Secrets 中配置。")

    st.markdown("---")

    st.markdown("### 🏭 业务场景")
    scene = st.selectbox(
        "选择当前问题的业务场景：",
        ["通用", "奶茶店经营", "电商客服", "企业内部培训", "SaaS 产品运营"],
        index=0
    )

    st.markdown("### 📊 使用统计")
    st.metric("累计提问次数", len(st.session_state["history"]))

    st.markdown("---")
    st.caption("提示：建议准备 2~3 个典型业务场景问题，面试时现场演示。")


# ================= 6. 右侧主内容区域 =================

st.markdown(
    """
    <div style="display:flex; align-items:center; margin-bottom:8px;">
        <div class="title-emoji">🤖</div>
        <div class="title-text">AI 客服助手小队</div>
    </div>
    <div style="color:#64748b; margin-bottom:20px;">
        输入你的业务问题，小队会协同给出 <b>任务拆解</b> 和 <b>可执行建议</b>。
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown('<div class="main-card">', unsafe_allow_html=True)

# === 大号输入区域（占据卡片顶部，不再有多余白条） ===
st.markdown("#### 📝 请输入问题")
default_placeholder = "例如：我开了一家奶茶店，最近利润下降，希望分析原因并给出改进建议。"
question = st.text_area(
    label="",
    placeholder=default_placeholder,
    key="user_question",
    height=90,
    label_visibility="collapsed"
)

# 按钮行
col_btn1, col_btn2 = st.columns([1, 6])
with col_btn1:
    submit = st.button("立即提问")
with col_btn2:
    st.write("")

st.markdown("---")

# ================= 提交逻辑 =================

if submit:
    if not question.strip():
        st.warning("请先输入一个问题。")
    else:
        with st.spinner("小队正在协作分析，请稍候..."):
            broken_tasks, t1 = run_task_breaker(question, scene)
            advice, t2 = run_advisor(question, broken_tasks, scene)

        total_t = round(t1 + t2, 2)

        # 写入历史记录
        st.session_state["history"].append({
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "scene": scene,
            "question": question,
            "broken_tasks": broken_tasks,
            "advice": advice,
            "duration": total_t,
        })

        st.success(f"分析完成，共耗时约 {total_t} 秒。")

        st.markdown("### 📣 回答：")
        st.markdown('<div class="answer-box">', unsafe_allow_html=True)
        st.markdown(advice)
        st.markdown('</div>', unsafe_allow_html=True)

        with st.expander("🔍 查看任务拆解过程"):
            st.markdown('<div class="task-box">', unsafe_allow_html=True)
            st.markdown(broken_tasks)
            st.markdown('</div>', unsafe_allow_html=True)
else:
    st.info("在上方输入你的问题，然后点击 **立即提问**。")

st.markdown('</div>', unsafe_allow_html=True)


# ================= 7. 历史记录 =================

st.markdown("### 🕒 历史记录")
if not st.session_state["history"]:
    st.caption("暂无历史记录。每提问一次，这里会多一条，用来给面试官演示。")
else:
    for i, record in enumerate(reversed(st.session_state["history"]), start=1):
        title = f"{record['time']} · [{record['scene']}] {record['question'][:30]}..."
        with st.expander(title):
            st.markdown("**原始问题：**")
            st.write(record["question"])

            st.markdown("**任务拆解：**")
            st.markdown(f"<div class='task-box'>{record['broken_tasks']}</div>", unsafe_allow_html=True)

            st.markdown("**建议方案：**")
            st.markdown(f"<div class='answer-box'>{record['advice']}</div>", unsafe_allow_html=True)

            st.caption(f"本轮耗时约 {record['duration']} 秒")
