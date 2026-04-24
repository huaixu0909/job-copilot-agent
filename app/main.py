import asyncio
import os

from agents import Runner

from app.agent import job_copilot_agent


DEMO_INPUT = """
Here is the job description:

AI Agent Engineer Intern
Responsibilities:
- Build AI agents for internal workflow automation and user-facing copilots.
- Work with Python, FastAPI, REST APIs, and OpenAI API integrations.
- Implement tool calling, prompt design, RAG workflows, and basic evaluation.
- Collaborate with the team and communicate findings clearly.
- Bonus if you know LangGraph, vector databases, or observability tools.

Requirements:
- Experience with Python and API development.
- Familiarity with LLM applications or prompt engineering.
- Comfortable reading documentation and building prototypes quickly.

Here is my profile:

Computer science student. I have used Python for coursework, built a small Flask API,
used Git and GitHub in team projects, and written basic pytest tests.
I do not have direct RAG or LangGraph project experience yet, but I can learn quickly.
"""


async def run_demo(user_input: str) -> str:
    result = await Runner.run(job_copilot_agent, user_input)
    return str(result.final_output)


async def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("Missing OPENAI_API_KEY. Set it before running this demo.")

    print("Press Enter to run the built-in demo, or paste a one-line custom prompt.")
    user_input = input("Input: ").strip()
    if not user_input:
        user_input = DEMO_INPUT

    output = await run_demo(user_input)
    print("\n=== Agent Output ===\n")
    print(output)


if __name__ == "__main__":
    asyncio.run(main())
