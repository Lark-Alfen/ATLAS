# ─────────────────────────────────────────────
#  ATLAS — Agent Manager
#  Routes tasks to the correct worker-validator pair.
#  Only Summary gets validated to stay under rate limits.
#  No frameworks — pure Python orchestration.
# ─────────────────────────────────────────────

import time
from config import VALIDATION_THRESHOLD, MAX_AGENT_RETRIES, AGENT_DELAY_SEC

from .summarizer import SummarizerAgent
from .overview import OverviewAgent
from .keypoints import KeyPointsAgent
from .quiz import QuizAgent
from .validators import SummaryValidator


# Tasks that go through the validator pipeline
VALIDATED_TASKS = {"summarize"}


class AgentManager:
    """
    Central manager that:
      1. Holds all agent instances
      2. Routes task names to the correct worker (and validator if applicable)
      3. Runs worker → validator → retry loop ONLY for validated tasks
      4. Runs direct single-shot calls for everything else
    """

    def __init__(self):
        # ── Worker Agents ──
        self._workers = {
            "summarize":  SummarizerAgent(),
            "overview":   OverviewAgent(),
            "keypoints":  KeyPointsAgent(),
            "quiz":       QuizAgent(),
        }

        # ── Validator Agents (only for summary) ──
        self._validators = {
            "summarize":  SummaryValidator(),
        }

    def get_worker(self, task_name):
        agent = self._workers.get(task_name)
        if not agent:
            raise ValueError(f"Worker agent '{task_name}' not found.")
        return agent

    def get_validator(self, task_name):
        return self._validators.get(task_name)

    def run_task(self, task_name, transcript, progress_callback=None):
        """
        Execute a task. If the task is in VALIDATED_TASKS, run the full
        worker → validator → retry loop. Otherwise, run worker once.
        """
        worker = self.get_worker(task_name)
        validator = self.get_validator(task_name)

        def _log(msg):
            print(f"  [Manager] {msg}")
            if progress_callback:
                progress_callback(msg)

        # ── Direct execution (no validation) ──
        if task_name not in VALIDATED_TASKS or validator is None:
            _log(f"{worker.name} — generating...")
            output = worker.execute(transcript)
            time.sleep(AGENT_DELAY_SEC)
            _log(f"{worker.name} — done (direct, no validation)")

            return {
                "output":         output,
                "score":          None,
                "feedback":       None,
                "attempts":       1,
                "agent_name":     worker.name,
                "validator_name": None,
                "validated":      False,
            }

        # ── Validated execution (worker → validator → retry) ──
        best_output   = None
        best_score    = 0
        best_feedback = ""
        feedback      = None

        for attempt in range(1, MAX_AGENT_RETRIES + 2):
            # Worker
            if attempt == 1:
                _log(f"{worker.name} — generating (attempt {attempt})...")
            else:
                _log(f"{worker.name} — retrying with feedback (attempt {attempt})...")

            output = worker.execute(transcript, feedback=feedback)
            time.sleep(AGENT_DELAY_SEC)

            # Validator
            _log(f"{validator.name} — validating...")
            validation = validator.execute(transcript, output)
            time.sleep(AGENT_DELAY_SEC)

            score    = validation["score"]
            feedback = validation["feedback"]
            is_valid = validation["is_valid"]

            _log(f"{validator.name} — score: {score}/10")

            if score > best_score:
                best_output   = output
                best_score    = score
                best_feedback = feedback

            # Accept if good enough
            if is_valid:
                _log(f"{worker.name} — accepted (score {score}/10, attempt {attempt})")
                return {
                    "output":         output,
                    "score":          score,
                    "feedback":       feedback,
                    "attempts":       attempt,
                    "agent_name":     worker.name,
                    "validator_name": validator.name,
                    "validated":      True,
                }

            # Check retries
            if attempt > MAX_AGENT_RETRIES:
                _log(f"{worker.name} — max retries, using best (score {best_score}/10)")
                break
            else:
                _log(f"{worker.name} — score too low ({score}/10), retrying...")

        return {
            "output":         best_output,
            "score":          best_score,
            "feedback":       best_feedback,
            "attempts":       MAX_AGENT_RETRIES + 1,
            "agent_name":     worker.name,
            "validator_name": validator.name,
            "validated":      True,
        }

    def run_all(self, transcript, progress_callback=None):
        """Run all 4 task pipelines in sequence."""
        results = {}
        tasks = ["summarize", "overview", "keypoints", "quiz"]

        for task_name in tasks:
            results[task_name] = self.run_task(
                task_name, transcript, progress_callback
            )

        return results