# 🤖 AI 客服助手小队（Multi-Agent System）

基于 **阿里云 DashScope 通义千问** 和 **Streamlit** 实现的多角色协同「客服助手」Demo。  
适合作为 **AI 应用工程师求职项目**，展示你对：

- 多智能体/多角色协作
- 大模型 API 调用与工程封装
- 前后端联调（命令行 + Web 界面）
- 配置管理与部署（本地 + Streamlit Cloud）

的理解与实践能力。

---

## 🌟 功能简介

给定一个业务问题，例如：

> 我开了一家奶茶店，最近利润下降，希望分析原因并给出改进建议。

AI 客服助手小队会扮演多个「角色」，协同给出结论：

1. **任务拆解员**  
   - 理解你的需求  
   - 用自己的话复述问题  
   - 拆解成多个清晰的子任务  

2. **建议顾问**  
   - 结合原始问题 + 任务拆解结果  
   - 针对每个子任务给出具体、可执行的建议  
   - 输出 Markdown 列表形式的改进方案  

你可以通过：

- `python main.py` 在命令行中体验  
- `streamlit run web_app.py` 在浏览器中使用可视化界面  

---

## 🧱 技术栈

- **语言**：Python 3.9+  
- **LLM 服务**：阿里云 DashScope · 通义千问（Qwen）  
- **前端界面**：Streamlit  
- **配置管理**：python-dotenv（.env + Streamlit Secrets）  
- **HTTP 调用**：requests  

---

## 📁 项目结构

```bash
multi_agent_project/
├─ venv/                    # 虚拟环境（本地使用，不上传）
├─ main.py                  # 终端版多角色问答（纯阿里云）
├─ web_app.py               # Streamlit Web 前端
├─ .env                     # 本地环境变量（存放阿里云 API KEY，不上传）
├─ requirements.txt         # 依赖列表
└─ .gitignore               # Git 忽略配置（忽略 venv / .env 等）