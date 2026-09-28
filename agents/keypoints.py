# ─────────────────────────────────────────────
#  ATLAS — Key Points Agent (Worker)
#  Extracts all important points from the lecture.
# ─────────────────────────────────────────────

from .agent_base import AgentBase
from config import WORKER_CTX_CHARS, LLM_MODEL_LIGHT

class KeyPointsAgent(AgentBase):
    """
    Worker Agent 3: Takes a lecture transcript and extracts
    every important key point — definitions, facts, methods,
    tips, and warnings.
    """

    def __init__(self):
        super().__init__(
            name="Key Points Agent",
            role="Expert Study Notes Creator",
            backstory=(
                "You are a meticulous study notes creator who never misses "
                "an important detail. You extract core concepts, definitions, "
                "facts, figures, methods, practical tips, and warnings from "
                "lectures. Your notes are comprehensive, clearly organized "
                "with bullet points, and ready for exam revision."
            ),
            temperature=0.3,
            model=LLM_MODEL_LIGHT,
        )

    def execute(self, transcript, feedback=None):
        """
        Extract key points from the transcript.

        Args:
            transcript: Full lecture transcript text.
            feedback:   Optional validator feedback for retry attempts.

        Returns:
            Key points text as a string.
        """
        system = self._build_system_prompt()

        user = (
            "Extract all important key points from this lecture. Include:\n"
            "- Core concepts and definitions\n"
            "- Important facts and figures\n"
            "- Practical steps or methods mentioned\n"
            "- Warnings, tips, or advice given\n\n"
            "Use clear bullet points. Be comprehensive — do not miss anything "
            "important.\n\n"
            f"TRANSCRIPT:\n{transcript}"
        )

        if feedback:
            user += (
                "\n\n--- VALIDATOR FEEDBACK (improve your output based on this) ---\n"
                f"{feedback}"
            )

        return self.call(system, user, max_chars=WORKER_CTX_CHARS)
