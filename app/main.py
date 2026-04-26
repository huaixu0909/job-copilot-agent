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
from app.state import ConversationStateStore, build_prompt_with_state


DEMO_INPUT = "请根据知识库中的目标岗位和我的简历，帮我做岗位差距分析。"


def _load_dotenv_if_present() -> None:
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
    _load_dotenv_if_present()

    model_id = os.getenv("LLM_MODEL_ID", "").strip()
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "").strip()

    if not model_id:
        raise RuntimeError("缺少 LLM_MODEL_ID，请在环境变量或项目根目录的 .env 中设置。")
    if not api_key:
        raise RuntimeError("缺少 LLM_API_KEY，请在环境变量或项目根目录的 .env 中设置。")

    if base_url:
        client = AsyncOpenAI(base_url=base_url, api_key=api_key)
        set_default_openai_client(client=client, use_for_tracing=False)
        set_default_openai_api("chat_completions")
        set_tracing_disabled(disabled=True)
    else:
        os.environ.setdefault("OPENAI_API_KEY", api_key)

    return model_id


async def run_turn(user_input: str, state_store: ConversationStateStore) -> str:
    model_id = _configure_model_provider()
    prompt = build_prompt_with_state(user_input, state_store.state)
    result = await Runner.run(job_copilot_agent, prompt, run_config=RunConfig(model=model_id))
    output = str(result.final_output)
    state_store.update_after_turn(user_input=user_input, assistant_output=output)
    return output


async def main() -> None:
    state_store = ConversationStateStore(project_root=Path(__file__).resolve().parents[1])

    print("已进入多轮会话模式。")
    print("直接按回车可运行内置 RAG 示例。")
    print("输入 exit 可退出，输入 reset 可清空当前会话状态。")

    while True:
        user_input = input("\n请输入内容：").strip()

        if user_input.lower() == "exit":
            print("已退出会话。")
            break

        if user_input.lower() == "reset":
            state_store.reset()
            print("已清空当前会话状态。")
            continue

        if not user_input:
            user_input = DEMO_INPUT

        output = await run_turn(user_input, state_store)
        print("\n=== Agent 输出结果 ===\n")
        print(output)


if __name__ == "__main__":
    asyncio.run(main())
