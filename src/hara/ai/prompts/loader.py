"""Prompt template loader."""

from pathlib import Path
from jinja2 import Environment, FileSystemLoader

PROMPTS_DIR = Path(__file__).parent


def load_prompt(template_name: str, **kwargs) -> str:
    """Load and render a prompt template."""
    env = Environment(loader=FileSystemLoader(PROMPTS_DIR))
    template = env.get_template(template_name)
    return template.render(**kwargs)


def load_system_prompt(language: str = "en") -> str:
    """Load system prompt with language instruction."""
    base_prompt = (PROMPTS_DIR / "system.md").read_text()

    if language == "zh":
        lang_instruction = "\n\n# CRITICAL LANGUAGE REQUIREMENT\n\nYou MUST respond in Chinese (简体中文). This is a strict requirement:\n- ALL training notes must be in Chinese\n- ALL explanations must be in Chinese\n- ALL workout descriptions must be in Chinese\n- Do NOT use English except for technical terms that have no Chinese equivalent"
    else:
        lang_instruction = "\n\nRespond in English."

    return base_prompt + lang_instruction
