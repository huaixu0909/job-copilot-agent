import json
import re
from typing import Iterable

from agents import function_tool


TECH_KEYWORDS = {
    "Python": ["python"],
    "TypeScript": ["typescript", "ts", "node.js", "nodejs"],
    "FastAPI": ["fastapi"],
    "Flask": ["flask"],
    "Django": ["django"],
    "SQL": ["sql", "postgresql", "mysql", "sqlite"],
    "Git": ["git", "github", "gitlab"],
    "Docker": ["docker", "container"],
    "REST API": ["rest api", "api design", "http api"],
    "RAG": ["rag", "retrieval augmented generation", "retrieval"],
    "Vector Database": ["vector db", "vector database", "pinecone", "weaviate", "faiss", "chroma"],
    "Prompt Engineering": ["prompt engineering", "prompt design"],
    "LLM Application": ["llm", "large language model", "openai api", "gpt"],
    "Agent Framework": ["langchain", "langgraph", "autogen", "crewai", "agents sdk"],
    "Tool Calling": ["tool calling", "function calling", "tools api"],
    "Evaluation": ["eval", "evaluation", "benchmark"],
    "Logging / Observability": ["logging", "tracing", "observability", "monitoring"],
    "Testing": ["pytest", "unit test", "testing"],
}

SOFT_SKILL_KEYWORDS = {
    "Communication": ["communication", "communicate", "written", "verbal"],
    "Problem Solving": ["problem solving", "analytical", "solve problems"],
    "Ownership": ["ownership", "self-driven", "proactive"],
    "Teamwork": ["team player", "collaboration", "teamwork", "cross-functional"],
}


def _normalize_text(text: str) -> str:
    # 统一做小写和空白压缩，便于后续关键词匹配。
    return re.sub(r"\s+", " ", text.strip().lower())


def _unique_keep_order(items: Iterable[str]) -> list[str]:
    # 去重但保留原始顺序，避免输出重复技能项。
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _extract_matching_lines(job_text: str) -> list[str]:
    # 从 JD 中挑出更像“要求/职责”的行，作为后续分析依据。
    lines = []
    for raw_line in job_text.splitlines():
        line = raw_line.strip(" -*\t")
        if not line:
            continue
        lowered = line.lower()
        if any(token in lowered for token in ["require", "must", "experience", "proficient", "familiar", "responsible", "bonus"]):
            lines.append(line)
    return _unique_keep_order(lines)


def _extract_keyword_hits(source_text: str, keyword_map: dict[str, list[str]]) -> list[str]:
    # 根据关键词词典，从文本里命中预设的技能标签。
    normalized = _normalize_text(source_text)
    hits = []
    for label, patterns in keyword_map.items():
        if any(pattern in normalized for pattern in patterns):
            hits.append(label)
    return hits


def _phrase_in_profile(phrase: str, profile_text: str) -> bool:
    # 先尝试整短语匹配；如果不命中，再退化为 token 级别的近似匹配。
    normalized_profile = _normalize_text(profile_text)
    lowered_phrase = phrase.lower()
    if lowered_phrase in normalized_profile:
        return True

    tokens = [token for token in re.split(r"[^a-zA-Z0-9+#]+", lowered_phrase) if len(token) > 2]
    if not tokens:
        return False

    match_count = sum(1 for token in tokens if token in normalized_profile)
    return match_count >= max(1, len(tokens) - 1)


@function_tool
def extract_requirements(job_text: str) -> str:
    """从岗位描述中提取较可能的要求，并返回结构化 JSON。"""
    # 这是第一个本地工具：把非结构化 JD 先整理成结构化字段。
    requirement_lines = _extract_matching_lines(job_text)
    hard_skills = _extract_keyword_hits(job_text, TECH_KEYWORDS)
    soft_skills = _extract_keyword_hits(job_text, SOFT_SKILL_KEYWORDS)

    summary = {
        "hard_skills": hard_skills,
        "soft_skills": soft_skills,
        "requirement_lines": requirement_lines[:12],
        "top_requirements": _unique_keep_order(hard_skills + soft_skills)[:10],
    }
    return json.dumps(summary, ensure_ascii=False, indent=2)


@function_tool
def generate_gap_analysis(requirements: list[str], profile: str) -> str:
    """将岗位要求与候选人背景进行比对，并返回结构化 JSON。"""
    # 这是第二个本地工具：把“岗位要求”和“候选人背景”做显式对比。
    matched = []
    missing = []
    for requirement in requirements:
        if _phrase_in_profile(requirement, profile):
            matched.append(requirement)
        else:
            missing.append(requirement)

    priorities = missing[:3]
    analysis = {
        "matched_strengths": matched,
        "missing_requirements": missing,
        "priority_gaps": priorities,
        "positioning_advice": [
            "强调已经做过的课程项目、自动化脚本、数据处理或 Web API 经验。",
            "如果缺少真实实习经历，用可运行 demo、README 和测试来补工程可信度。",
            "优先补齐 priority_gaps，并在简历里写成具体项目结果。",
        ],
    }
    return json.dumps(analysis, ensure_ascii=False, indent=2)
