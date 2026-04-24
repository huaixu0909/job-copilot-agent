# job-copilot-agent

这是一个用于 Day 1 学习的 AI Agent 入门项目，基于 OpenAI Agents SDK 实现。

## 项目目标

构建一个简单的求职分析 Agent，实现以下流程：

1. 读取岗位 JD
2. 提取其中较可能的技能要求
3. 与候选人背景进行对比
4. 输出简短的能力差距分析

## 项目结构

```text
app/
  agent.py
  main.py
  tools.py
README.md
```

## 运行方式

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install openai-agents
python -m app.main
```

## 模型配置

请在项目根目录创建 `.env` 文件：

```text
LLM_MODEL_ID=glm-5.1
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://aihubmix.com/v1
```

程序会自动读取 `.env`。  
如果设置了 `LLM_BASE_URL`，则会按兼容 OpenAI 的第三方服务方式进行调用，并切换到 `chat_completions` 模式。

## 当前功能

- 支持本地函数工具调用
- 支持 Agent 指令编排
- 支持基于工具的简单工作流
- 支持从岗位描述中提取常见要求
- 支持将岗位要求与候选人背景做缺口分析

## 这个 Demo 做了什么

输入一段岗位描述和一段候选人背景后，Agent 会：

1. 调用 `extract_requirements(job_text)` 提取岗位要求
2. 调用 `generate_gap_analysis(requirements, profile)` 分析候选人匹配度
3. 最终输出一份简洁报告，包括：
   - 岗位概述
   - 提取出的要求
   - 候选人优势
   - 主要差距
   - 下一步行动建议

## 下一步建议

- 增加 Streamlit Web 界面
- 将输出保存为 JSON 文件
- 增加自动化测试
- 后续将关键词匹配升级为更强的结构化提取流程
