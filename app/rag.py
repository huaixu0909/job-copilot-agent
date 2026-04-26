import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_BASE_ROOT = PROJECT_ROOT / "knowledge_base"
SUPPORTED_EXTENSIONS = {".md", ".txt"}
DEFAULT_TOP_K = 5

SOURCE_TYPE_DIRS = {
    "resume": "resume",
    "project": "projects",
    "job": "jobs",
    "note": "notes",
}


@dataclass
class KnowledgeChunk:
    chunk_id: str
    doc_id: str
    source_type: str
    title: str
    path: str
    section: str
    text: str


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def _tokenize(text: str) -> set[str]:
    english_tokens = re.findall(r"[a-zA-Z0-9_+#.-]+", text.lower())
    chinese_blocks = re.findall(r"[\u4e00-\u9fff]{2,}", text)

    chinese_tokens = set()
    for block in chinese_blocks:
        chinese_tokens.add(block)
        if len(block) == 2:
            chinese_tokens.add(block)
        else:
            for index in range(len(block) - 1):
                chinese_tokens.add(block[index : index + 2])

    return set(english_tokens) | chinese_tokens


def _split_into_sections(content: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_title = "正文"
    current_lines: list[str] = []

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            if current_lines:
                sections.append((current_title, "\n".join(current_lines).strip()))
                current_lines = []
            continue

        if line.startswith("#"):
            if current_lines:
                sections.append((current_title, "\n".join(current_lines).strip()))
                current_lines = []
            current_title = line.lstrip("#").strip() or "正文"
            continue

        current_lines.append(line)

    if current_lines:
        sections.append((current_title, "\n".join(current_lines).strip()))

    return sections


def _chunk_section(section_title: str, section_text: str, max_chars: int = 500) -> list[tuple[str, str]]:
    if len(section_text) <= max_chars:
        return [(section_title, section_text)]

    chunks: list[tuple[str, str]] = []
    paragraphs = [paragraph.strip() for paragraph in section_text.split("\n") if paragraph.strip()]
    current_chunk: list[str] = []
    current_length = 0

    for paragraph in paragraphs:
        if current_length + len(paragraph) > max_chars and current_chunk:
            chunks.append((section_title, "\n".join(current_chunk).strip()))
            current_chunk = [paragraph]
            current_length = len(paragraph)
        else:
            current_chunk.append(paragraph)
            current_length += len(paragraph)

    if current_chunk:
        chunks.append((section_title, "\n".join(current_chunk).strip()))

    return chunks


def load_knowledge_chunks() -> list[KnowledgeChunk]:
    chunks: list[KnowledgeChunk] = []
    if not KNOWLEDGE_BASE_ROOT.exists():
        return chunks

    for source_type, dir_name in SOURCE_TYPE_DIRS.items():
        source_dir = KNOWLEDGE_BASE_ROOT / dir_name
        if not source_dir.exists():
            continue

        for file_path in sorted(source_dir.rglob("*")):
            if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS or not file_path.is_file():
                continue

            content = file_path.read_text(encoding="utf-8")
            doc_id = file_path.stem
            title = file_path.stem.replace("_", " ")
            section_pairs = _split_into_sections(content)

            chunk_index = 0
            for section_title, section_text in section_pairs:
                for chunk_section, chunk_text in _chunk_section(section_title, section_text):
                    chunks.append(
                        KnowledgeChunk(
                            chunk_id=f"{doc_id}_{chunk_index}",
                            doc_id=doc_id,
                            source_type=source_type,
                            title=title,
                            path=str(file_path.relative_to(PROJECT_ROOT)),
                            section=chunk_section,
                            text=chunk_text,
                        )
                    )
                    chunk_index += 1

    return chunks


def retrieve_chunks(question: str, source_types: list[str] | None = None, top_k: int = DEFAULT_TOP_K) -> list[dict]:
    selected_types = {source_type.strip() for source_type in (source_types or []) if source_type.strip()}
    all_chunks = load_knowledge_chunks()
    if selected_types:
        all_chunks = [chunk for chunk in all_chunks if chunk.source_type in selected_types]

    question_tokens = _tokenize(question)
    scored_chunks: list[tuple[int, int, KnowledgeChunk]] = []

    for chunk in all_chunks:
        chunk_tokens = _tokenize(chunk.text + " " + chunk.title + " " + chunk.section)
        overlap = len(question_tokens & chunk_tokens)
        if overlap == 0:
            continue
        scored_chunks.append((overlap, len(chunk.text), chunk))

    scored_chunks.sort(key=lambda item: (-item[0], -item[1]))
    top_chunks = [item[2] for item in scored_chunks[:top_k]]

    return [
        {
            "chunk_id": chunk.chunk_id,
            "doc_id": chunk.doc_id,
            "source_type": chunk.source_type,
            "title": chunk.title,
            "path": chunk.path,
            "section": chunk.section,
            "text": chunk.text,
        }
        for chunk in top_chunks
    ]


def serialize_chunks(chunks: list[dict]) -> str:
    return json.dumps(chunks, ensure_ascii=False, indent=2)


def list_knowledge_base_summary() -> str:
    counts = {source_type: 0 for source_type in SOURCE_TYPE_DIRS}
    for chunk in load_knowledge_chunks():
        counts[chunk.source_type] += 1
    return json.dumps(counts, ensure_ascii=False, indent=2)
