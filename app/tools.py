import json
import re
from typing import Iterable

from agents import function_tool

from app.rag import retrieve_chunks, serialize_chunks


TECH_KEYWORDS = {
    "Python": ["python", "python开发", "python 编程", "python语言"],
    "TypeScript": ["typescript", "ts", "node.js", "nodejs", "typescript开发", "前端脚本开发"],
    "FastAPI": ["fastapi", "fastapi开发", "fastapi 框架"],
    "Flask": ["flask", "flask开发", "flask 框架"],
    "Django": ["django", "django开发", "django 框架"],
    "SQL": ["sql", "postgresql", "mysql", "sqlite", "数据库", "关系型数据库", "sql优化"],
    "Git": ["git", "github", "gitlab", "版本控制", "代码管理"],
    "Docker": ["docker", "container", "容器", "容器化"],
    "REST API": ["rest api", "api design", "http api", "接口开发", "api 开发", "后端接口", "restful api"],
    "RAG": ["rag", "retrieval augmented generation", "retrieval", "检索增强生成", "检索增强", "检索式问答"],
    "Vector Database": [
        "vector db",
        "vector database",
        "pinecone",
        "weaviate",
        "faiss",
        "chroma",
        "向量数据库",
        "向量检索",
        "向量库",
    ],
    "Prompt Engineering": ["prompt engineering", "prompt design", "提示词工程", "提示词设计", "prompt优化"],
    "LLM Application": ["llm", "large language model", "openai api", "gpt", "大模型应用", "大语言模型应用", "模型应用开发"],
    "Agent Framework": ["langchain", "langgraph", "autogen", "crewai", "agents sdk", "agent框架", "agent 框架", "智能体框架"],
    "Tool Calling": ["tool calling", "function calling", "tools api", "工具调用", "函数调用", "外部工具调用"],
    "Evaluation": ["eval", "evaluation", "benchmark", "评测", "评估", "效果评估", "基准测试"],
    "Logging / Observability": ["logging", "tracing", "observability", "monitoring", "日志", "可观测性", "链路追踪", "监控"],
    "Testing": ["pytest", "unit test", "testing", "测试", "单元测试", "自动化测试"],
}

SOFT_SKILL_KEYWORDS = {
    "Communication": ["communication", "communicate", "written", "verbal", "沟通能力", "表达能力", "书面表达", "口头表达"],
    "Problem Solving": ["problem solving", "analytical", "solve problems", "解决问题", "分析能力", "独立分析"],
    "Ownership": ["ownership", "self-driven", "proactive", "责任心", "主动性", "自驱力", "主人翁意识"],
    "Teamwork": ["team player", "collaboration", "teamwork", "cross-functional", "团队协作", "合作能力", "跨团队合作"],
}


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _unique_keep_order(items: Iterable[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _extract_matching_lines(job_text: str) -> list[str]:
    lines = []
    for raw_line in job_text.splitlines():
        line = raw_line.strip(" -*\t")
        if not line:
            continue
        lowered = line.lower()
        if any(
            token in lowered
            for token in [
                "require",
                "must",
                "experience",
                "proficient",
                "familiar",
                "responsible",
                "bonus",
                "要求",
                "职责",
                "负责",
                "熟悉",
                "了解",
                "优先",
            ]
        ):
            lines.append(line)
    return _unique_keep_order(lines)


def _extract_keyword_hits(source_text: str, keyword_map: dict[str, list[str]]) -> list[str]:
    normalized = _normalize_text(source_text)
    hits = []
    for label, patterns in keyword_map.items():
        if any(pattern in normalized for pattern in patterns):
            hits.append(label)
    return hits


def _phrase_in_profile(phrase: str, profile_text: str) -> bool:
    normalized_profile = _normalize_text(profile_text)
    lowered_phrase = phrase.lower()
    if lowered_phrase in normalized_profile:
        return True

    tokens = [token for token in re.split(r"[^a-zA-Z0-9+\u4e00-\u9fff]+", lowered_phrase) if len(token) > 1]
    if not tokens:
        return False

    match_count = sum(1 for token in tokens if token in normalized_profile)
    return match_count >= max(1, len(tokens) - 1)


@function_tool
def route_question(question: str) -> str:
    """识别用户问题类型，并给出建议检索范围。"""
    normalized = _normalize_text(question)

    if any(keyword in normalized for keyword in ["面试", "自我介绍", "why fit", "interview", "适合这个岗位"]):
        task_type = "interview_answer"
        source_types = ["resume", "project", "job"]
    elif any(keyword in normalized for keyword in ["简历", "bullet", "改写", "优化", "润色"]):
        task_type = "resume_optimization"
        source_types = ["resume", "project", "job"]
    else:
        task_type = "gap_analysis"
        source_types = ["job", "resume", "project"]

    return json.dumps(
        {
            "task_type": task_type,
            "source_types": source_types,
            "top_k": 5,
        },
        ensure_ascii=False,
        indent=2,
    )


@function_tool
def retrieve_knowledge(question: str, source_types: list[str], top_k: int = 5) -> str:
    """从本地知识库检索相关片段，返回带来源的结构化 JSON。"""
    chunks = retrieve_chunks(question=question, source_types=source_types, top_k=top_k)
    return serialize_chunks(chunks)


@function_tool
def extract_requirements(job_text: str) -> str:
    """从岗位描述中提取较可能的要求，并返回结构化 JSON。"""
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
            "优先强调与你匹配度最高的项目经历和 API/工程化经验。",
            "缺少直接经历时，用可运行 demo、README、测试和复盘说明来补可信度。",
            "围绕 priority_gaps 安排下一周学习重点，并把成果写进简历。",
        ],
    }
    return json.dumps(analysis, ensure_ascii=False, indent=2)
