# ─────────────────────────────────────────────
#  ATLAS — Centralized Configuration
# ─────────────────────────────────────────────

import os
from dotenv import load_dotenv

load_dotenv()

# ── API Configuration ──
GROQ_API_KEY         = os.getenv("GROQ_API_KEY")
GROQ_BASE_URL        = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")

# ── Model Configuration ──
WHISPER_MODEL        = "whisper-large-v3"
LLM_MODEL            = "llama-3.3-70b-versatile"      
LLM_MODEL_LIGHT      = "llama-3.1-8b-instant"

# ── Audio Configuration ──
SAMPLE_RATE          = 44100
AUDIO_CHUNK_MIN      = 5            # Split audio into 5-min chunks
MAX_CHUNK_MB         = 24           # Stay under Groq's 25MB limit
DEFAULT_REC_FILE     = "mic_output.wav"
YT_AUDIO_TEMPLATE    = "yt_audio.%(ext)s"

# ── Export Configuration ──
PDF_OUTPUT_NAME      = "lecture_summary.pdf"
WORD_OUTPUT_NAME     = "lecture_summary.docx"
JSON_OUTPUT_NAME     = "lecture_summary.json"

# ── Directory Configuration ──
ARTIFACTS_ROOT       = "artifacts"
INPUTS_DIR_NAME      = "inputs"
OUTPUTS_DIR_NAME     = "outputs"
FILE_UPLOAD_DIR      = os.path.join(ARTIFACTS_ROOT, "file", "uploads")
KEEP_SOURCE_FILES    = True

# ── Multi-Agent Configuration ──
VALIDATION_THRESHOLD = 7            # Minimum score (1-10) to accept output
MAX_AGENT_RETRIES    = 2            # Max retry attempts per agent if validation fails

# ── App Metadata ──
APP_TITLE            = "ATLAS"
VERSION_TAG          = "v2.0"
CSS_FILE             = "style.css"
ACCEPTED_FORMATS     = ["wav", "mp3", "m4a", "mp4", "avi", "mov"]

# ── Transcript Limits (keep under Groq's 12k TPM) ──
WORKER_CTX_CHARS     = 6000         # Max transcript chars sent to worker agents
VALIDATOR_CTX_CHARS  = 3000         # Max transcript chars sent to validators
AGENT_DELAY_SEC      = 15           # 15 seconds between calls to stay under rate limit