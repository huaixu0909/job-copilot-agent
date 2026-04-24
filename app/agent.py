from agents import Agent

from app.tools import extract_requirements, generate_gap_analysis


# 这个 Agent 的职责很单一：
# 1. 先调用 extract_requirements 提取 JD 要求
# 2. 再调用 generate_gap_analysis 分析候选人差距
# 3. 最后把工具结果整理成适合人阅读的报告
job_copilot_agent = Agent(
    name="Job Copilot Agent",
    instructions=(
        "你是一个面向实习求职者的 AI 求职副驾。"
        "当用户提供岗位描述和候选人背景时，"
        "你必须先调用 extract_requirements(job_text)。"
        "然后读取返回的 JSON，从 top_requirements 中整理出干净的扁平要求列表，"
        "再调用 generate_gap_analysis(requirements, profile)。"
        "最后输出一份简洁报告，包含以下部分："
        "1. 岗位概述 "
        "2. 提取出的要求 "
        "3. 候选人优势 "
        "4. 主要差距 "
        "5. 接下来 3 个行动。"
        "不要虚构候选人背景中不存在的经历。"
    ),
    tools=[extract_requirements, generate_gap_analysis],
)
