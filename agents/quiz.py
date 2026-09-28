# ─────────────────────────────────────────────
#  ATLAS — Quiz Generator Agent (Worker)
#  Generates exam-style questions from the lecture.
# ─────────────────────────────────────────────

from .agent_base import AgentBase
from config import WORKER_CTX_CHARS, LLM_MODEL_LIGHT

class QuizAgent(AgentBase):
    """
    Worker Agent 4: Takes a lecture transcript and generates
    a set of quiz questions — both MCQs and short-answer —
    for self-assessment and exam preparation.
    """

    def __init__(self):
        super().__init__(
            name="Quiz Agent",
            role="Expert Exam Question Designer",
            backstory=(
                "You are an experienced academic who designs exam questions "
                "that test true understanding, not just memorization. You "
                "create a balanced mix of multiple-choice questions (with "
                "4 options and one correct answer clearly marked) and "
                "short-answer questions. Your questions cover all major "
                "topics from the lecture and range from basic recall to "
                "deeper conceptual understanding."
            ),
            temperature=0.4,
            model=LLM_MODEL_LIGHT,
        )

    def execute(self, transcript, feedback=None):
        """
        Generate quiz questions from the transcript.

        Args:
            transcript: Full lecture transcript text.
            feedback:   Optional validator feedback for retry attempts.

        Returns:
            Formatted quiz questions as a string.
        """
        system = self._build_system_prompt(
            extra_instructions=(
                "FORMAT RULES (follow exactly):\n"
                "- Generate 5 Multiple Choice Questions and 5 Short Answer Questions\n"
                "- For MCQs: number them, provide 4 options (A/B/C/D), mark the correct answer\n"
                "- For Short Answer: number them, provide the expected answer\n"
                "- Cover different topics from the lecture, not just one area\n"
                "- Use this exact structure:\n\n"
                "MULTIPLE CHOICE QUESTIONS\n"
                "1. [Question]\n"
                "   A) [Option]\n"
                "   B) [Option]\n"
                "   C) [Option]\n"
                "   D) [Option]\n"
                "   Correct Answer: [Letter]\n\n"
                "SHORT ANSWER QUESTIONS\n"
                "1. [Question]\n"
                "   Answer: [Expected answer]"
            )
        )

        user = (
            "Generate quiz questions from this lecture transcript. "
            "Cover all major topics discussed.\n\n"
            f"TRANSCRIPT:\n{transcript}"
        )

        if feedback:
            user += (
                "\n\n--- VALIDATOR FEEDBACK (improve your output based on this) ---\n"
                f"{feedback}"
            )

        return self.call(system, user, max_chars=WORKER_CTX_CHARS)
