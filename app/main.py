import asyncio
import os
import sys
from pathlib import Path

from openai import AsyncOpenAI

from agents import RunConfig, Runner, set_default_openai_api, set_default_openai_client, set_tracing_disabled

# 兼容直接执行 `app/main.py` 的场景，确保项目根目录进入导入路径。
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent import job_copilot_agent


DEMO_INPUT = """
这里是岗位描述：

AI Agent 开发实习生
岗位职责：
- 使用 Python 开发 AI Agent，用于内部流程自动化和用户侧 Copilot。
- 对接 API，完成工具调用、Prompt 设计、RAG 流程和基础评估。
- 与团队协作，快速阅读文档并完成原型开发。
- 了解 LangGraph、向量数据库或可观测性工具者优先。

岗位要求：
- 熟悉 Python 和 API 开发。
- 了解大模型应用或 Prompt Engineering。
- 具备良好的沟通能力和快速学习能力。

这里是我的背景：

我是计算机专业学生，做过 Python 课程项目，写过一个 Flask 小型 API，
在团队项目里使用过 Git 和 GitHub，也写过基础 pytest 测试。
目前还没有 RAG 和 LangGraph 的直接项目经验，但学习速度比较快。
"""


def _load_dotenv_if_present() -> None:
    # 如果项目根目录存在 .env，则优先从中读取模型配置。
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _configure_model_provider() -> str:
    # 统一在这里处理模型名、API Key 和第三方兼容服务地址。
    _load_dotenv_if_present()

    model_id = os.getenv("LLM_MODEL_ID", "").strip()
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "").strip()

    if not model_id:
        raise RuntimeError("缺少 LLM_MODEL_ID，请在环境变量或项目根目录的 .env 中设置。")
    if not api_key:
        raise RuntimeError("缺少 LLM_API_KEY，请在环境变量或项目根目录的 .env 中设置。")

    if base_url:
        # 如果提供了 base_url，则按兼容 OpenAI 的第三方服务接入。
        client = AsyncOpenAI(base_url=base_url, api_key=api_key)
        set_default_openai_client(client=client, use_for_tracing=False)
        # 很多兼容 OpenAI 的第三方服务优先支持 Chat Completions 接口。
        set_default_openai_api("chat_completions")
        set_tracing_disabled(disabled=True)
    else:
        # 如果没有 base_url，就按官方 OpenAI 默认方式读取 OPENAI_API_KEY。
        os.environ.setdefault("OPENAI_API_KEY", api_key)

    return model_id


async def run_demo(user_input: str) -> str:
    # 这里是真正执行 Agent 的入口：先完成模型配置，再把用户输入交给 Runner。
    model_id = _configure_model_provider()
    result = await Runner.run(job_copilot_agent, user_input, run_config=RunConfig(model=model_id))
    return str(result.final_output)


async def main() -> None:
    # 为空时使用内置 demo；不为空时使用用户粘贴的自定义输入。
    print("直接按回车可运行内置示例，也可以粘贴你自己的岗位描述和个人背景。")
    user_input = input("请输入内容：").strip()
    if not user_input:
        user_input = DEMO_INPUT

    output = await run_demo(user_input)
    print("\n=== Agent 输出结果 ===\n")
    print(output)


if __name__ == "__main__":
    asyncio.run(main())
