# ─────────────────────────────────────────────
#  ATLAS — Summarizer Agent (Worker)
#  Generates a comprehensive lecture summary.
# ─────────────────────────────────────────────

from .agent_base import AgentBase
from config import WORKER_CTX_CHARS

class SummarizerAgent(AgentBase):
    """
    Worker Agent 1: Takes a lecture transcript and produces
    a clear, comprehensive summary of the main ideas.
    """

    def __init__(self):
        super().__init__(
            name="Summarizer Agent",
            role="Expert Lecture Summarizer",
            backstory=(
                "You have years of experience condensing complex academic lectures "
                "into clear, comprehensive summaries. You never miss a main idea, "
                "argument, or conclusion. Your summaries are thorough yet concise, "
                "written in well-structured paragraphs that flow logically."
            ),
            temperature=0.3,
        )

    def execute(self, transcript, feedback=None):
        """
        Generate a summary from the transcript.

        Args:
            transcript: Full lecture transcript text.
            feedback:   Optional validator feedback for retry attempts.

        Returns:
            Summary text as a string.
        """
        system = self._build_system_prompt()

        user = (
            "Summarize this lecture transcript. Focus on the main ideas, "
            "arguments, key decisions, and conclusions. Write in well-structured "
            "paragraphs. Be thorough but concise.\n\n"
            f"TRANSCRIPT:\n{transcript}"
        )

        if feedback:
            user += (
                "\n\n--- VALIDATOR FEEDBACK (improve your output based on this) ---\n"
                f"{feedback}"
            )

        return self.call(system, user, max_chars=WORKER_CTX_CHARS)
