# ─────────────────────────────────────────────
#  ATLAS — Audio Transcription (Groq Whisper)
#  Handles any file size by chunking.
# ─────────────────────────────────────────────

import os
import math
from pydub import AudioSegment
from .llm import get_client
from config import WHISPER_MODEL, AUDIO_CHUNK_MIN, MAX_CHUNK_MB


def split_audio_if_needed(file_path):
    """
    Split audio into chunks under 25MB for Groq's Whisper limit.

    Args:
        file_path: Path to the audio file.

    Returns:
        Tuple of (list_of_chunk_paths, was_split_boolean).
    """
    file_size_mb = os.path.getsize(file_path) / (1024 * 1024)

    if file_size_mb <= MAX_CHUNK_MB:
        return [file_path], False

    print(f"  [Transcription] File is {file_size_mb:.1f}MB — splitting into chunks...")

    ext = os.path.splitext(file_path)[1].lower()
    format_map = {
        ".mp3": "mp3", ".wav": "wav", ".m4a": "m4a",
        ".mp4": "mp4", ".webm": "webm", ".ogg": "ogg",
    }
    fmt = format_map.get(ext, "mp3")

    audio = AudioSegment.from_file(file_path, format=fmt)
    chunk_ms = AUDIO_CHUNK_MIN * 60 * 1000
    total_chunks = math.ceil(len(audio) / chunk_ms)

    chunk_paths = []
    temp_dir = os.path.dirname(file_path)

    for i in range(total_chunks):
        start = i * chunk_ms
        end = min((i + 1) * chunk_ms, len(audio))
        chunk = audio[start:end]

        chunk_path = os.path.join(temp_dir, f"chunk_{i}.mp3")
        chunk.export(chunk_path, format="mp3")
        chunk_size = os.path.getsize(chunk_path) / (1024 * 1024)
        print(f"  [Transcription] Chunk {i + 1}/{total_chunks}: {chunk_size:.1f}MB")
        chunk_paths.append(chunk_path)

    return chunk_paths, True


def transcribe_audio(file_path):
    """
    Transcribe audio using Groq Whisper API.
    Automatically splits large files into chunks.

    Args:
        file_path: Path to audio file (any format/size).

    Returns:
        Full transcript as a string.

    Raises:
        RuntimeError: If transcription fails.
    """
    try:
        client = get_client()
        chunk_paths, was_split = split_audio_if_needed(file_path)

        full_transcript = ""
        total = len(chunk_paths)

        for i, chunk_path in enumerate(chunk_paths):
            label = f"chunk {i + 1}/{total}" if total > 1 else "audio"
            print(f"  [Transcription] Transcribing {label}...")

            with open(chunk_path, "rb") as audio_file:
                transcript = client.audio.transcriptions.create(
                    model=WHISPER_MODEL,
                    file=audio_file,
                    response_format="text",
                )

            full_transcript += str(transcript) + " "
            print(f"  [Transcription] {label} done.")

            # Clean up temp chunks only (not the original file)
            if was_split:
                os.remove(chunk_path)

        return full_transcript.strip()

    except Exception as exc:
        raise RuntimeError(f"Transcription failed: {exc}")
