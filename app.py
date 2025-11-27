# app.py —— 基于 FastAPI 的 AI 客服助手小队 Web 服务（阿里云 DashScope）
# 不依赖 Streamlit，可在 Render 上部署。

import os
import time
from typing import Optional

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# 1. 初始化 DashScope 配置（本地从 .env 读取，线上从环境变量读取）
load_dotenv()
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
QWEN_MODEL = os.getenv("QWEN_MODEL", "qwen-turbo")

app = FastAPI(title="AI 客服助手小队 - FastAPI 版")

# 2. 配置模板目录
templates = Jinja2Templates(directory="templates")

# 可选：静态文件目录（如有 css/js 可用）
if not os.path.exists("static"):
    os.makedirs("static")
app.mount("/static", StaticFiles(directory="static"), name="static")


def call_qwen(prompt: str) -> tuple[str, float]:
    """调用阿里云 DashScope 通义千问，返回 (文本结果, 耗时秒数)"""
    if not DASHSCOPE_API_KEY:
        return "❌ 未找到 DASHSCOPE_API_KEY，请在环境变量中配置。", 0.0

    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    headers = {
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
        "Content-Type": "application/json",
    }
    data = {
        "model": QWEN_MODEL,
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


def build_task_breaker_prompt(question: str, scene: str) -> str:
    scene_prefix = f"【业务场景：{scene}】\n" if scene != "通用" else ""
    return f"""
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


def build_advisor_prompt(question: str, broken_tasks: str, scene: str) -> str:
    scene_prefix = f"【业务场景：{scene}】\n" if scene != "通用" else ""
    return f"""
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


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """首页：渲染表单"""
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "question": "",
            "scene": "通用",
            "broken_tasks": None,
            "advice": None,
            "duration": None,
            "api_ok": bool(DASHSCOPE_API_KEY),
            "model": QWEN_MODEL,
        },
    )


@app.post("/analyze", response_class=HTMLResponse)
async def analyze(
    request: Request,
    question: str = Form(...),
    scene: str = Form("通用"),
):
    """处理表单提交：多角色协作"""
    if not question.strip():
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "question": "",
                "scene": scene,
                "broken_tasks": None,
                "advice": "❌ 请输入一个问题。",
                "duration": None,
                "api_ok": bool(DASHSCOPE_API_KEY),
                "model": QWEN_MODEL,
            },
        )

    # 1）任务拆解员
    tb_prompt = build_task_breaker_prompt(question, scene)
    broken_tasks, t1 = call_qwen(tb_prompt)

    # 2）建议顾问
    adv_prompt = build_advisor_prompt(question, broken_tasks, scene)
    advice, t2 = call_qwen(adv_prompt)

    duration = round(t1 + t2, 2)

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "question": question,
            "scene": scene,
            "broken_tasks": broken_tasks,
            "advice": advice,
            "duration": duration,
            "api_ok": bool(DASHSCOPE_API_KEY),
            "model": QWEN_MODEL,
        },
    )


# 本地调试用：uvicorn app:app --reload
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)