"""Versioned prompt loader for VERITAS agents."""

from pathlib import Path

PROMPT_BUNDLE_VERSION = "v1.0"
_PROMPTS_DIR = Path(__file__).resolve().parent


def load_prompt(agent_name: str) -> tuple[str, str]:
    """Load prompt template text and its version for the given agent."""
    prompt_path = _PROMPTS_DIR / f"{agent_name}.txt"
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt file missing for agent '{agent_name}': {prompt_path}")
    return prompt_path.read_text(encoding="utf-8").strip(), PROMPT_BUNDLE_VERSION
