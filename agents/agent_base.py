# ─────────────────────────────────────────────
#  ATLAS — Agent Base Class
#  Shared prompt building and LLM call wrapper.
# ─────────────────────────────────────────────

from abc import ABC, abstractmethod
from core.llm import call_llm


class AgentBase(ABC):

    def __init__(self, name, role, backstory, temperature=0.3, model=None):
        self.name        = name
        self.role        = role
        self.backstory   = backstory
        self.temperature = temperature
        self.model       = model  # None = use default LLM_MODEL

    @abstractmethod
    def execute(self, *args, **kwargs):
        pass

    def _build_system_prompt(self, extra_instructions=""):
        prompt = (
            f"Role: {self.role}\n\n"
            f"Backstory: {self.backstory}\n\n"
            "Produce high-quality, detailed output. "
            "Do NOT include any meta-commentary about yourself or your role."
        )
        if extra_instructions:
            prompt += f"\n\n{extra_instructions}"
        return prompt

    def call(self, system_prompt, user_content, max_chars=None):
        if max_chars and len(user_content) > max_chars:
            user_content = user_content[:max_chars] + "\n\n[Transcript truncated for processing]"
            print(f"  [Agent] {self.name} — truncated input to {max_chars} chars")

        print(f"  [Agent] {self.name} — processing...")
        result = call_llm(
            system_prompt=system_prompt,
            user_content=user_content,
            temperature=self.temperature,
            model=self.model,
        )
        print(f"  [Agent] {self.name} — done.")
        return result
