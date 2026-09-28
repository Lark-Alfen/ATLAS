# ─────────────────────────────────────────────
#  ATLAS — Processing Pipeline
#  Input -> transcript -> agents -> export.
# ─────────────────────────────────────────────

import os
from datetime import datetime

from config import (
    ARTIFACTS_ROOT, INPUTS_DIR_NAME, OUTPUTS_DIR_NAME,
    DEFAULT_REC_FILE, KEEP_SOURCE_FILES,
)
from core.audio import record_audio, transcribe_youtube
from core.transcription import transcribe_audio
from core.export import EXPORTERS
from agents import AgentManager


_manager = None


def _get_manager():
    global _manager
    if _manager is None:
        _manager = AgentManager()
    return _manager


def _prepare_run_dirs(source_type):
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    base_dir = os.path.join(ARTIFACTS_ROOT, source_type, run_id)
    inputs_dir = os.path.join(base_dir, INPUTS_DIR_NAME)
    outputs_dir = os.path.join(base_dir, OUTPUTS_DIR_NAME)
    os.makedirs(inputs_dir, exist_ok=True)
    os.makedirs(outputs_dir, exist_ok=True)
    return {"base": base_dir, "inputs": inputs_dir, "outputs": outputs_dir}


def _obtain_transcript(source_type, file_path, youtube_url, duration, run_dirs):
    temps = []

    if source_type == "mic":
        file_path = record_audio(
            duration=duration,
            filename=os.path.join(run_dirs["inputs"], DEFAULT_REC_FILE),
        )
        if file_path is None:
            return None, temps
        transcript = transcribe_audio(file_path)
        temps.append(file_path)

    elif source_type == "file" and file_path:
        transcript = transcribe_audio(file_path)

    elif source_type == "youtube" and youtube_url:
        transcript, tmp = transcribe_youtube(youtube_url, output_dir=run_dirs["inputs"])
        temps.append(tmp)

    else:
        return None, temps

    return transcript, temps


def _cleanup(paths):
    for p in paths:
        if p and os.path.exists(p):
            os.remove(p)


def process_input(source_type="mic", file_path=None, youtube_url=None,
                  duration=10, export_format="PDF", progress_callback=None):
    try:
        if source_type not in ("mic", "file", "youtube"):
            return {"error": "Invalid input source."}

        run_dirs = _prepare_run_dirs(source_type)

        transcript, cleanup_files = _obtain_transcript(
            source_type, file_path, youtube_url, duration, run_dirs
        )

        if transcript is None:
            return {"error": "Failed to obtain transcript. Check your input."}

        manager = _get_manager()
        agent_results = manager.run_all(transcript, progress_callback)

        summary   = agent_results["summarize"]["output"]
        overview  = agent_results["overview"]["output"]
        keypoints = agent_results["keypoints"]["output"]
        quiz      = agent_results["quiz"]["output"]

        validation_scores = {}
        for task_name, result in agent_results.items():
            validation_scores[task_name] = {
                "score":          result["score"],
                "feedback":       result["feedback"],
                "attempts":       result["attempts"],
                "agent_name":     result["agent_name"],
                "validator_name": result["validator_name"],
                "validated":      result.get("validated", False),
            }

        fmt = export_format.upper()
        if fmt not in EXPORTERS:
            return {"error": f"Unsupported export format: {fmt}"}

        writer, output_name = EXPORTERS[fmt]
        output_file = os.path.join(run_dirs["outputs"], output_name)
        writer(summary, overview, keypoints, quiz, output_file)

        if not KEEP_SOURCE_FILES:
            _cleanup(cleanup_files)

        return {
            "transcript":        transcript,
            "overall_summary":   summary,
            "overview":          overview,
            "keypoints":         keypoints,
            "quiz":              quiz,
            "validation_scores": validation_scores,
            "output_file":       output_file,
        }

    except Exception as exc:
        return {"error": str(exc)}


def _cli():
    print("ATLAS — Multi-Agent Lecture Processor")
    print("=" * 40)
    print("1. Microphone")
    print("2. File")
    print("3. YouTube")
    selection = input("Enter choice [1/2/3]: ")

    dispatch = {
        "1": lambda: process_input(
            source_type="mic",
            duration=int(float(input("Duration (minutes): ")) * 60),
            export_format="PDF",
        ),
        "2": lambda: process_input(
            source_type="file",
            file_path=input("File path: "),
            export_format="PDF",
        ),
        "3": lambda: process_input(
            source_type="youtube",
            youtube_url=input("YouTube URL: "),
            export_format="PDF",
        ),
    }

    handler = dispatch.get(selection)
    if handler is None:
        print("Invalid choice.")
        return

    result = handler()

    if "error" in result:
        print("Error:", result["error"])
    else:
        print("\nResults generated!")
        print(f"File saved: {result['output_file']}")
        print("\nValidation Scores:")
        for task, info in result["validation_scores"].items():
            print(f"  {info['agent_name']}: {info['score']}/10 ({info['attempts']} attempt(s))")


if __name__ == "__main__":
    _cli()
