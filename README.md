# job-copilot-agent

这是一个基于 OpenAI Agents SDK 的求职场景 RAG Agent 原型。

## 当前版本实现了什么

这一版是第一版 RAG MVP，知识库只包含：

- 1 份简历
- 2 个项目说明
- 3 个岗位 JD

当前重点支持 3 类问题：

- 岗位差距分析
- 面试回答生成
- 简历优化建议

所有回答都要求带来源说明。

## 项目结构

```text
app/
  agent.py
  main.py
  rag.py
  state.py
  tools.py
knowledge_base/
  jobs/
  projects/
  resume/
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

程序会自动读取 `.env`。如果设置了 `LLM_BASE_URL`，则会按兼容 OpenAI 的第三方服务方式调用，并切换到 `chat_completions` 模式。

## RAG 工作流

1. 识别用户问题类型
2. 根据问题类型选择知识库范围
3. 从本地知识库检索相关片段
4. 必要时提取岗位要求并做差距分析
5. 生成最终回答，并附来源说明

## 会话状态

程序会在项目根目录写入：

```text
.job_copilot_state.json
```

它只保存最近几轮会话摘要，便于你继续追问，不会提交到 GitHub。

## 你现在可以直接测试的问题

- “请根据知识库中的目标岗位和我的简历，帮我做岗位差距分析。”
- “请根据知识库内容，帮我生成一段面试时的自我介绍。”
- “请根据岗位要求，帮我优化我的项目经历表述。”

## 后续建议

- 用你的真实简历替换 `knowledge_base/resume/`
- 用真实项目说明替换 `knowledge_base/projects/`
- 用目标岗位 JD 替换 `knowledge_base/jobs/`
- 下一步可以把本地关键词检索升级成向量检索
