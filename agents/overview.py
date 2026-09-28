# ─────────────────────────────────────────────
#  ATLAS — Overview Agent (Worker)
#  Creates a structured, hierarchical overview.
# ─────────────────────────────────────────────

from .agent_base import AgentBase
from config import WORKER_CTX_CHARS, LLM_MODEL_LIGHT

class OverviewAgent(AgentBase):
    """
    Worker Agent 2: Takes a lecture transcript and produces
    a structured overview with headings, subtopics, and
    logical topic progression.
    """

    def __init__(self):
        super().__init__(
            name="Overview Agent",
            role="Expert Educational Content Organizer",
            backstory=(
                "You specialize in creating structured, hierarchical overviews "
                "of educational content. You identify major themes, track topic "
                "progression, and show how ideas connect to each other. Your "
                "overviews use clear headings and subheadings that make complex "
                "lectures easy to navigate."
            ),
            temperature=0.3,
            model=LLM_MODEL_LIGHT,
        )

    def execute(self, transcript, feedback=None):
        """
        Generate a structured overview from the transcript.

        Args:
            transcript: Full lecture transcript text.
            feedback:   Optional validator feedback for retry attempts.

        Returns:
            Structured overview text as a string.
        """
        system = self._build_system_prompt()

        user = (
            "Create a detailed structured overview of this lecture. Include "
            "major themes, topic progression, and how ideas connect. Use "
            "headings and subheadings to organize the content clearly.\n\n"
            f"TRANSCRIPT:\n{transcript}"
        )

        if feedback:
            user += (
                "\n\n--- VALIDATOR FEEDBACK (improve your output based on this) ---\n"
                f"{feedback}"
            )

        return self.call(system, user, max_chars=WORKER_CTX_CHARS)
