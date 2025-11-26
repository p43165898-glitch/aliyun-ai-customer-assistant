# main.py
# =====================================================
# AI 客服助手小队（纯阿里云 DashScope 版）
# 不使用 crewai，不使用 openai，不使用 langchain
#
# 角色：
#   1. 任务拆解员：理解客户需求，拆解成子任务
#   2. 建议顾问  ：根据子任务和问题，给出改进建议
# =====================================================

import os
import sys
import requests
from dotenv import load_dotenv


# ================= 1. 初始化阿里云 DashScope =================

def init_dashscope():
    """从 .env 读取 DashScope API KEY 和模型名"""
    load_dotenv()
    api_key = os.getenv("DASHSCOPE_API_KEY")
    model = os.getenv("QWEN_MODEL", "qwen-turbo")

    print("DEBUG DASHSCOPE_API_KEY:", (api_key[:8] + "****") if api_key else None)
    print("DEBUG QWEN_MODEL:", model)

    if not api_key:
        print("错误：未在 .env 中找到 DASHSCOPE_API_KEY，请检查 .env 文件。")
        sys.exit(1)

    return api_key, model


# ================= 2. 阿里云通义千问调用封装 =================

def call_qwen(api_key: str, model: str, prompt: str) -> str:
    """调用阿里云 DashScope 通义千问，返回纯文本结果"""

    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    data = {
        "model": model,
        "input": {
            "prompt": prompt
        },
        "parameters": {
            "result_format": "text"
        }
    }

    try:
        resp = requests.post(url, headers=headers, json=data, timeout=60)
    except Exception as e:
        return f"❌ [DashScope 请求异常] {e}"

    if resp.status_code != 200:
        return f"❌ [DashScope HTTP {resp.status_code}] {resp.text}"

    try:
        js = resp.json()
    except Exception:
        return f"❌ [DashScope 返回内容无法解析] {resp.text}"

    try:
        return js["output"]["text"]
    except Exception:
        return f"❌ [DashScope 返回格式不符合预期] {js}"


# ================= 3. 多角色逻辑（代替 crewai 的 Agent） =================

def role_task_breaker(api_key: str, model: str, user_input: str) -> str:
    """角色 1：任务拆解员"""
    prompt = f"""
你是“任务拆解员”，擅长理解客户需求并拆解成具体子任务。

客户的问题是：
{user_input}

请你完成以下工作：
1. 用 1~2 句话用你自己的话复述客户的真实需求。
2. 把整个需求拆解为 3~5 个明确的子任务（用 Markdown 列表）。
3. 每个子任务标注目标说明。

请用简体中文回答。
"""
    return call_qwen(api_key, model, prompt)


def role_advisor(api_key: str, model: str, user_input: str, broken_tasks: str) -> str:
    """角色 2：建议顾问"""
    prompt = f"""
你是“建议顾问”，需要在任务拆解的基础上给出可执行的改进建议。

客户的问题：
{user_input}

任务拆解结果：
{broken_tasks}

请你完成以下工作：
1. 针对每个子任务给出 1~2 条具体建议，可以从成本、效率、体验等角度考虑。
2. 建议要尽量落地、可操作，不要只说空话。
3. 用 Markdown 列表输出。

请用简体中文回答。
"""
    return call_qwen(api_key, model, prompt)


# ================= 4. 主流程 =================

def main():
    print(">>> 正在运行：AI 客服助手小队（纯阿里云 DashScope 版，无 CrewAI / OpenAI） <<<\n")

    api_key, model = init_dashscope()

    print("====== AI 客服助手小队 ======")
    print("角色：")
    print("  1. 任务拆解员")
    print("  2. 建议顾问")
    print("说明：输入你的业务问题，小队会协同给出分析和方案。")
    print("输入 exit 退出。\n")

    while True:
        user_input = input("请输入你的问题（exit 退出）：").strip()
        if not user_input:
            continue
        if user_input.lower() == "exit":
            print("已退出。")
            break

        # 1）任务拆解员
        print("\n[1/2] 任务拆解员正在思考 ...")
        broken_tasks = role_task_breaker(api_key, model, user_input)
        print("\n【任务拆解员】结果：\n")
        print(broken_tasks)

        # 2）建议顾问
        print("\n[2/2] 建议顾问正在根据任务拆解给出建议 ...")
        advice = role_advisor(api_key, model, user_input, broken_tasks)
        print("\n【建议顾问】建议：\n")
        print(advice)

        print("\n======== 一轮协作完成，可以继续提问 ========\n")


if __name__ == "__main__":
    main()