import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path


STATE_FILENAME = ".job_copilot_state.json"
MAX_HISTORY_TURNS = 6
MAX_SUMMARY_CHARS = 800


@dataclass
class ConversationState:
    last_user_input: str = ""
    last_agent_output: str = ""
    history: list[dict[str, str]] = field(default_factory=list)


def _truncate(text: str, limit: int) -> str:
    compact = re.sub(r"\s+", " ", text.strip())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


def build_prompt_with_state(user_input: str, state: ConversationState) -> str:
    state_lines = [
        "【会话状态】",
        f"上一次用户输入摘要：{_truncate(state.last_user_input, 300) if state.last_user_input else '无'}",
        f"上一次 Agent 输出摘要：{_truncate(state.last_agent_output, 300) if state.last_agent_output else '无'}",
    ]

    if state.history:
        state_lines.append("最近对话：")
        for turn in state.history[-MAX_HISTORY_TURNS:]:
            state_lines.append(f"- 用户：{_truncate(turn.get('user', ''), 120)}")
            state_lines.append(f"- 助手：{_truncate(turn.get('assistant', ''), 120)}")

    state_lines.extend(["", "【用户当前输入】", user_input])
    return "\n".join(state_lines)


class ConversationStateStore:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.state_path = project_root / STATE_FILENAME
        self.state = self._load()

    def _load(self) -> ConversationState:
        if not self.state_path.exists():
            return ConversationState()

        try:
            raw = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return ConversationState()

        return ConversationState(
            last_user_input=raw.get("last_user_input", ""),
            last_agent_output=raw.get("last_agent_output", ""),
            history=raw.get("history", []),
        )

    def _save(self) -> None:
        self.state_path.write_text(
            json.dumps(asdict(self.state), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def update_after_turn(self, user_input: str, assistant_output: str) -> None:
        self.state.last_user_input = user_input
        self.state.last_agent_output = assistant_output
        self.state.history.append({"user": user_input, "assistant": assistant_output})
        self.state.history = self.state.history[-MAX_HISTORY_TURNS:]
        self._save()

    def reset(self) -> None:
        self.state = ConversationState()
        self._save()
