# ─────────────────────────────────────────────
#  ATLAS — Validator Agents
#  Each validator checks a worker agent's output,
#  scores it 1-10, and provides actionable feedback.
#  If score < threshold, the worker retries.
# ─────────────────────────────────────────────

import json
import re
from .agent_base import AgentBase
from config import VALIDATION_THRESHOLD, VALIDATOR_CTX_CHARS


def parse_validation(raw_text):
    """
    Robustly extract score, feedback, and is_valid from a validator's
    LLM response. Handles JSON, partial JSON, and plain text.

    Returns:
        dict with keys: score (int 1-10), feedback (str), is_valid (bool)
    """
    # Attempt 1: clean JSON parse
    try:
        d = json.loads(raw_text)
        score = min(10, max(1, int(d["score"])))
        return {
            "score": score,
            "feedback": str(d.get("feedback", "")),
            "is_valid": score >= VALIDATION_THRESHOLD,
        }
    except Exception:
        pass

    # Attempt 2: find JSON block embedded in text
    try:
        match = re.search(r'\{[^{}]+\}', raw_text, re.DOTALL)
        if match:
            d = json.loads(match.group())
            score = min(10, max(1, int(d["score"])))
            return {
                "score": score,
                "feedback": str(d.get("feedback", "")),
                "is_valid": score >= VALIDATION_THRESHOLD,
            }
    except Exception:
        pass

    # Attempt 3: regex for bare "X/10" pattern
    match = re.search(r'\b(\d{1,2})\s*/?\s*10\b', raw_text)
    score = min(10, max(1, int(match.group(1)))) if match else 7
    return {
        "score": score,
        "feedback": raw_text[:500],
        "is_valid": score >= VALIDATION_THRESHOLD,
    }


# ─────────────────────────────────────────────
#  Base Validator
# ─────────────────────────────────────────────

class BaseValidator(AgentBase):
    """
    Base class for all validators. Provides a standard validate()
    method that sends the transcript + worker output to the LLM
    and parses the structured score response.
    """

    def __init__(self, name, role, backstory, criteria):
        super().__init__(
            name=name,
            role=role,
            backstory=backstory,
            temperature=0.2,  # Low temp for consistent scoring
        )
        self.criteria = criteria

    def execute(self, transcript, worker_output):
        """
        Validate a worker agent's output against the source transcript.

        Args:
            transcript:    Original lecture transcript.
            worker_output: The text produced by the worker agent.

        Returns:
            dict with keys: score (int), feedback (str), is_valid (bool)
        """
        # Truncate transcript for validators — they don't need the full thing
        ctx = transcript[:VALIDATOR_CTX_CHARS]

        system = (
            f"Role: {self.role}\n"
            f"Backstory: {self.backstory}\n\n"
            "You are a strict quality assessor. Evaluate the output below.\n"
            "You MUST respond with ONLY a valid JSON object — no extra text, "
            "no markdown, no explanation outside the JSON:\n"
            '{"score": <integer 1-10>, "feedback": "<specific actionable feedback>", '
            '"is_valid": <true if score >= 7, false otherwise>}'
        )

        user = (
            f"ORIGINAL TRANSCRIPT (excerpt):\n{ctx}\n\n"
            f"OUTPUT TO VALIDATE:\n{worker_output}\n\n"
            f"EVALUATION CRITERIA:\n{self.criteria}\n\n"
            "Score this output 1-10 based on the criteria above. "
            "If the score is below 7, provide specific feedback on what "
            "needs to be improved. Respond with JSON only."
        )

        raw = self.call(system, user)
        return parse_validation(raw)


# ─────────────────────────────────────────────
#  Summary Validator
# ─────────────────────────────────────────────

class SummaryValidator(BaseValidator):
    """Validates the Summarizer Agent's output."""

    def __init__(self):
        super().__init__(
            name="Summary Validator",
            role="Summary Quality Assessor",
            backstory=(
                "You specialize in evaluating academic summaries for accuracy, "
                "completeness, and clarity. You catch missing topics, inaccuracies, "
                "and poorly structured writing."
            ),
            criteria=(
                "1. Accuracy — Does the summary faithfully represent the transcript?\n"
                "2. Completeness — Are all major topics and ideas covered?\n"
                "3. Clarity — Is it well-written and easy to understand?\n"
                "4. Conciseness — Is it free of unnecessary padding or repetition?\n"
                "5. Structure — Do paragraphs flow logically?"
            ),
        )


# ─────────────────────────────────────────────
#  Overview Validator
# ─────────────────────────────────────────────

class OverviewValidator(BaseValidator):
    """Validates the Overview Agent's output."""

    def __init__(self):
        super().__init__(
            name="Overview Validator",
            role="Overview Structure Assessor",
            backstory=(
                "You specialize in evaluating the structural quality of "
                "educational content outlines. You verify that overviews "
                "are properly organized, hierarchical, and complete."
            ),
            criteria=(
                "1. Structure — Are headings and subheadings used properly?\n"
                "2. Coverage — Are all major lecture topics represented?\n"
                "3. Hierarchy — Is the organization logical and hierarchical?\n"
                "4. Connections — Does it show how topics relate to each other?\n"
                "5. Clarity — Is it easy to scan and navigate?"
            ),
        )


# ─────────────────────────────────────────────
#  Key Points Validator
# ─────────────────────────────────────────────

class KeyPointsValidator(BaseValidator):
    """Validates the Key Points Agent's output."""

    def __init__(self):
        super().__init__(
            name="Key Points Validator",
            role="Key Points Completeness Assessor",
            backstory=(
                "You specialize in verifying that study notes capture every "
                "important detail from a lecture. You check for missing "
                "concepts, definitions, facts, and practical takeaways."
            ),
            criteria=(
                "1. Completeness — Are all important points captured?\n"
                "2. Accuracy — Are the points factually correct vs the transcript?\n"
                "3. Specificity — Are points specific rather than vague?\n"
                "4. Organization — Are bullet points clearly structured?\n"
                "5. Usefulness — Would a student find these useful for revision?"
            ),
        )


# ─────────────────────────────────────────────
#  Quiz Validator
# ─────────────────────────────────────────────

class QuizValidator(BaseValidator):
    """Validates the Quiz Agent's output."""

    def __init__(self):
        super().__init__(
            name="Quiz Validator",
            role="Quiz Quality Assessor",
            backstory=(
                "You specialize in evaluating exam questions for relevance, "
                "accuracy, and pedagogical value. You verify that questions "
                "test real understanding and that answers are correct."
            ),
            criteria=(
                "1. Relevance — Are questions based on the lecture content?\n"
                "2. Accuracy — Are the marked correct answers actually correct?\n"
                "3. Coverage — Do questions span different topics from the lecture?\n"
                "4. Difficulty Mix — Is there a range from basic to conceptual?\n"
                "5. Format — Are MCQs and short-answer questions properly formatted?"
            ),
        )
