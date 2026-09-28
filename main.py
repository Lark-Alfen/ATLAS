import json
import time
import os
from datetime import datetime

import streamlit as st
from pipeline import process_input
from config import APP_TITLE, CSS_FILE, ACCEPTED_FORMATS, VERSION_TAG, FILE_UPLOAD_DIR


# ──────────────────────────────────────────────
#  HELPERS
# ──────────────────────────────────────────────

def _inject_css():
    with open(CSS_FILE, encoding="utf-8") as css_handle:
        st.markdown("<style>{}</style>".format(css_handle.read()), unsafe_allow_html=True)


def _html(body):
    st.markdown(body, unsafe_allow_html=True)


def _ensure_session_defaults():
    defaults = {
        "processing": False,
        "history": [],
        "current_result": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _save_temp_file(uploaded):
    os.makedirs(FILE_UPLOAD_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    safe_name = os.path.basename(uploaded.name).replace(" ", "_")
    tmp = os.path.join(FILE_UPLOAD_DIR, "{}_{}".format(timestamp, safe_name))
    with open(tmp, "wb") as out:
        out.write(uploaded.getvalue())
    return tmp


def _record_history(source_type, result):
    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "result": result,
        "type": source_type,
    }
    st.session_state.history.append(entry)


def _score_color(score):
    """Return CSS color based on validation score."""
    if score is None:
        return "#58a6ff"   # blue — not validated
    if score >= 8:
        return "#00d4aa"   # green — great
    elif score >= 7:
        return "#ffc145"   # yellow — acceptable
    else:
        return "#ff6b6b"   # red — below threshold


def _score_badge_html(task_name, validation_scores):
    """Generate the small score badge HTML for a result section."""
    if not validation_scores or task_name not in validation_scores:
        return ""
    info = validation_scores[task_name]
    score = info["score"]
    validated = info.get("validated", False)

    # Not validated — show "direct" badge
    if not validated or score is None:
        return (
            '<span style="background: rgba(88,166,255,0.12); color: #58a6ff;'
            ' padding: 0.15rem 0.5rem; border-radius: 10px; font-size: 0.7rem;'
            ' font-weight: 600;">direct</span>'
        )

    # Validated — show score badge
    attempts = info["attempts"]
    color = _score_color(score)
    attempt_text = "1st pass" if attempts == 1 else f"{attempts} attempts"
    return (
        '<div style="display: flex; align-items: center; gap: 0.5rem;">'
        '   <span style="background: rgba({r},{g},{b},0.12); color: {color};'
        '    padding: 0.15rem 0.5rem; border-radius: 10px; font-size: 0.7rem;'
        '    font-weight: 600;">{score}/10</span>'
        '   <span style="color: rgba(230,237,243,0.35); font-size: 0.65rem;">{attempts}</span>'
        '</div>'
    ).format(
        r=int(color[1:3], 16),
        g=int(color[3:5], 16),
        b=int(color[5:7], 16),
        color=color, score=score, attempts=attempt_text
    )

# ──────────────────────────────────────────────
#  SIDEBAR
# ──────────────────────────────────────────────

def _render_sidebar():
    with st.sidebar:
        _html(
            '<div style="text-align: center; padding: 1.5rem 0 1rem 0;">'
            '   <div style="font-size: 1.5rem; font-weight: 700; color: #00d4aa;'
            '    letter-spacing: 0.15em;">ATLAS</div>'
            '   <div style="font-size: 0.7rem; color: rgba(230,237,243,0.35);'
            '    letter-spacing: 0.05em; margin-top: 0.3rem;">Multi-Agent Lecture Processing</div>'
            '</div>'
        )

        st.markdown("---")

        # Export format
        st.markdown("##### Export Format")
        export_format = st.selectbox(
            "Export Format",
            ["PDF", "WORD", "JSON"],
            index=0,
            label_visibility="collapsed",
        )
        st.session_state["export_format"] = export_format

        st.markdown("---")

        # Session stats
        st.markdown("##### Session")
        col1, col2 = st.columns(2)
        col1.metric("Processed", len(st.session_state.history))
        col2.metric("Version", VERSION_TAG)

        st.markdown("---")

        # Pipeline info — now showing all 8 agents
        st.markdown("##### Agent Pipeline")
        _html(
            '<div style="font-size: 0.75rem; color: rgba(230,237,243,0.5); line-height: 2.2;">'
            '   <div style="color: rgba(230,237,243,0.7); font-weight: 600; margin-bottom: 0.3rem;">'
            '       Transcription</div>'
            '   <div style="padding-left: 0.5rem;">Whisper Large v3</div>'
            '   <div style="color: rgba(230,237,243,0.7); font-weight: 600; margin-top: 0.6rem; margin-bottom: 0.3rem;">'
            '       Worker Agents</div>'
            '   <div style="padding-left: 0.5rem;">Agent 1 — Summarizer</div>'
            '   <div style="padding-left: 0.5rem;">Agent 3 — Overview Creator</div>'
            '   <div style="padding-left: 0.5rem;">Agent 5 — Key Points Extractor</div>'
            '   <div style="padding-left: 0.5rem;">Agent 7 — Quiz Generator</div>'
            '   <div style="color: rgba(230,237,243,0.7); font-weight: 600; margin-top: 0.6rem; margin-bottom: 0.3rem;">'
            '       Validator Agents</div>'
            '   <div style="padding-left: 0.5rem;">Agent 2 — Summary Validator</div>'
            '   <div style="padding-left: 0.5rem;">Agent 4 — Overview Validator</div>'
            '   <div style="padding-left: 0.5rem;">Agent 6 — Key Points Validator</div>'
            '   <div style="padding-left: 0.5rem;">Agent 8 — Quiz Validator</div>'
            '   <div style="color: rgba(230,237,243,0.7); font-weight: 600; margin-top: 0.6rem; margin-bottom: 0.3rem;">'
            '       Export</div>'
            '   <div style="padding-left: 0.5rem;">PDF / Word / JSON</div>'
            '</div>'
        )

        st.markdown("---")
        _html(
            '<div style="text-align: center; font-size: 0.65rem; color: rgba(230,237,243,0.2);'
            ' padding-top: 0.5rem;">'
            '   B.Tech AIML Final Year Project<br>'
            '   2026 ATLAS</div>'
        )


# ──────────────────────────────────────────────
#  PROCESSING
# ──────────────────────────────────────────────

def _run_pipeline(source_type, params):
    export_format = st.session_state.get("export_format", "PDF")

    status_container = st.empty()
    progress_bar = st.progress(0)

    steps = [
        ("Downloading and transcribing audio...", 10),
        ("Agent 1: Summarizer generating...", 20),
        ("Agent 2: Validating summary...", 30),
        ("Agent 3: Overview generating...", 40),
        ("Agent 4: Validating overview...", 50),
        ("Agent 5: Extracting key points...", 60),
        ("Agent 6: Validating key points...", 70),
        ("Agent 7: Generating quiz questions...", 80),
        ("Agent 8: Validating quiz...", 90),
        ("Exporting results...", 95),
    ]

    # Show initial step and kick off the pipeline
    status_container.text(steps[0][0])
    progress_bar.progress(steps[0][1])

    result = process_input(
        source_type=source_type,
        export_format=export_format,
        **params,
    )

    # Animate through remaining steps for visual feedback
    for step_text, pct in steps[1:]:
        status_container.text(step_text)
        progress_bar.progress(pct)
        time.sleep(0.15)

    progress_bar.progress(100)
    time.sleep(0.3)
    status_container.empty()
    progress_bar.empty()

    return result


# ──────────────────────────────────────────────
#  VALIDATION SCORES PANEL
# ──────────────────────────────────────────────

def _render_validation_panel(validation_scores):
    """Render a compact panel showing all agent validation scores."""
    if not validation_scores:
        return

    cols = st.columns(4)
    task_labels = {
        "summarize": "Summary",
        "overview": "Overview",
        "keypoints": "Key Points",
        "quiz": "Quiz",
    }

    for i, (task_name, label) in enumerate(task_labels.items()):
        if task_name in validation_scores:
            info = validation_scores[task_name]
            validated = info.get("validated", False)

            with cols[i]:
                if validated and info["score"] is not None:
                    score = info["score"]
                    attempts = info["attempts"]
                    color = _score_color(score)
                    attempt_label = "1st pass" if attempts == 1 else f"{attempts} attempts"

                    _html(
                        '<div class="score-card" style="text-align: center; padding: 0.8rem;">'
                        '   <div style="font-size: 1.6rem; font-weight: 700; color: {color};">'
                        '       {score}</div>'
                        '   <div style="font-size: 0.65rem; color: rgba(230,237,243,0.4);'
                        '    margin-top: 0.15rem;">/10</div>'
                        '   <div style="font-size: 0.8rem; font-weight: 500; color: rgba(230,237,243,0.8);'
                        '    margin-top: 0.4rem;">{label}</div>'
                        '   <div style="font-size: 0.65rem; color: rgba(230,237,243,0.3);'
                        '    margin-top: 0.15rem;">{attempts}</div>'
                        '</div>'.format(color=color, score=score, label=label, attempts=attempt_label)
                    )
                else:
                    _html(
                        '<div class="score-card" style="text-align: center; padding: 0.8rem;">'
                        '   <div style="font-size: 1.2rem; font-weight: 600; color: rgba(88,166,255,0.6);">'
                        '       --</div>'
                        '   <div style="font-size: 0.8rem; font-weight: 500; color: rgba(230,237,243,0.8);'
                        '    margin-top: 0.4rem;">{label}</div>'
                        '   <div style="font-size: 0.65rem; color: rgba(230,237,243,0.3);'
                        '    margin-top: 0.15rem;">direct</div>'
                        '</div>'.format(label=label)
                    )


# ──────────────────────────────────────────────
#  RESULTS
# ──────────────────────────────────────────────

def _render_results(result):
    if result is None:
        return

    if "error" in result:
        st.error("Pipeline Error: " + result["error"])
        return

    validation_scores = result.get("validation_scores", {})

    _html(
        '<div class="results-header fade-in">'
        '   <div class="results-title">Analysis Complete</div>'
        '   <div style="color: rgba(230,237,243,0.5); font-size: 0.9rem;">'
        '       All 8 agents finished successfully</div>'
        '</div>'
    )

    # Validation scores panel
    _render_validation_panel(validation_scores)

    # Transcript
    if "transcript" in result:
        with st.expander("Full Transcript"):
            transcript_text = result["transcript"]
            word_count = len(transcript_text.split())
            col_a, col_b = st.columns(2)
            col_a.caption("{} words".format(word_count))
            col_b.caption("{} characters".format(len(transcript_text)))
            st.text_area("transcript_area", transcript_text, height=200, label_visibility="collapsed")

    # Results tabs — now with Quiz
    tab_summary, tab_overview, tab_keypoints, tab_quiz = st.tabs([
        "Summary", "Overview", "Key Points", "Quiz"
    ])

    with tab_summary:
        score_html = _score_badge_html("summarize", validation_scores)
        _html(
            '<div class="glass-container fade-in">'
            '   <div style="display: flex; align-items: center; justify-content: space-between;'
            '    margin-bottom: 1rem;">'
            '       <span style="font-weight: 600; font-size: 1rem;">Overall Summary</span>'
            '       {badge}'
            '   </div>'
            '   <div style="color: rgba(230,237,243,0.82); line-height: 1.85; font-size: 0.92rem;">'
            '       {content}</div>'
            '</div>'.format(
                badge=score_html,
                content=result.get("overall_summary", "No summary generated.").replace("\n", "<br>")
            )
        )

    with tab_overview:
        score_html = _score_badge_html("overview", validation_scores)
        _html(
            '<div class="glass-container fade-in">'
            '   <div style="display: flex; align-items: center; justify-content: space-between;'
            '    margin-bottom: 1rem;">'
            '       <span style="font-weight: 600; font-size: 1rem;">Structured Overview</span>'
            '       {badge}'
            '   </div>'
            '   <div style="color: rgba(230,237,243,0.82); line-height: 1.85; font-size: 0.92rem;">'
            '       {content}</div>'
            '</div>'.format(
                badge=score_html,
                content=result.get("overview", "No overview generated.").replace("\n", "<br>")
            )
        )

    with tab_keypoints:
        score_html = _score_badge_html("keypoints", validation_scores)
        _html(
            '<div class="glass-container fade-in">'
            '   <div style="display: flex; align-items: center; justify-content: space-between;'
            '    margin-bottom: 1rem;">'
            '       <span style="font-weight: 600; font-size: 1rem;">Key Points</span>'
            '       {badge}'
            '   </div>'
            '   <div style="color: rgba(230,237,243,0.82); line-height: 1.85; font-size: 0.92rem;">'
            '       {content}</div>'
            '</div>'.format(
                badge=score_html,
                content=result.get("keypoints", "No key points generated.").replace("\n", "<br>")
            )
        )

    with tab_quiz:
        score_html = _score_badge_html("quiz", validation_scores)
        _html(
            '<div class="glass-container fade-in">'
            '   <div style="display: flex; align-items: center; justify-content: space-between;'
            '    margin-bottom: 1rem;">'
            '       <span style="font-weight: 600; font-size: 1rem;">Quiz Questions</span>'
            '       {badge}'
            '   </div>'
            '   <div style="color: rgba(230,237,243,0.82); line-height: 1.85; font-size: 0.92rem;">'
            '       {content}</div>'
            '</div>'.format(
                badge=score_html,
                content=result.get("quiz", "No quiz generated.").replace("\n", "<br>")
            )
        )

    # Downloads
    st.markdown("---")
    st.markdown("##### Download Results")
    dl1, dl2, dl3 = st.columns(3)

    outfile = result.get("output_file")
    if outfile and os.path.exists(outfile):
        with open(outfile, "rb") as dl:
            dl1.download_button(
                "Download " + st.session_state.get("export_format", "PDF"),
                dl.read(),
                file_name=os.path.basename(outfile),
                mime="application/octet-stream",
                use_container_width=True,
            )

    json_data = json.dumps({
        "transcript": result.get("transcript", ""),
        "summary": result.get("overall_summary", ""),
        "overview": result.get("overview", ""),
        "key_points": result.get("keypoints", ""),
        "quiz": result.get("quiz", ""),
        "validation_scores": result.get("validation_scores", {}),
        "generated_at": datetime.now().isoformat(),
        "generated_by": "ATLAS v2.0",
    }, indent=2)
    dl2.download_button(
        "Download JSON",
        json_data,
        file_name="atlas_output.json",
        mime="application/json",
        use_container_width=True,
    )

    text_data = (
        "ATLAS — Lecture Analysis\n"
        "{sep}\n\n"
        "SUMMARY\n{summary}\n\n"
        "OVERVIEW\n{overview}\n\n"
        "KEY POINTS\n{keypoints}\n\n"
        "QUIZ QUESTIONS\n{quiz}\n\n"
        "VALIDATION SCORES\n{scores}"
    ).format(
        sep="=" * 40,
        summary=result.get("overall_summary", ""),
        overview=result.get("overview", ""),
        keypoints=result.get("keypoints", ""),
        quiz=result.get("quiz", ""),
        scores="\n".join(
            "  {}: {}/10 ({} attempt{})".format(
                info["agent_name"], info["score"], info["attempts"],
                "s" if info["attempts"] > 1 else ""
            )
            for info in result.get("validation_scores", {}).values()
        ),
    )
    dl3.download_button(
        "Download TXT",
        text_data,
        file_name="atlas_output.txt",
        mime="text/plain",
        use_container_width=True,
    )


# ──────────────────────────────────────────────
#  HISTORY
# ──────────────────────────────────────────────

def _render_history():
    hist = st.session_state.history

    if not hist:
        _html(
            '<div class="glass-container" style="text-align: center; padding: 2.5rem;">'
            '   <div style="font-weight: 600; margin-bottom: 0.4rem;">No History Yet</div>'
            '   <div style="color: rgba(230,237,243,0.35); font-size: 0.85rem;">'
            '       Process a lecture to see results here</div>'
            '</div>'
        )
        return

    for idx, item in enumerate(reversed(hist)):
        num = len(hist) - idx
        source_labels = {"youtube": "YouTube", "file": "File Upload", "mic": "Microphone"}
        label = source_labels.get(item["type"], "Unknown")

        with st.expander("Session {} — {} — {}".format(num, label, item["timestamp"])):
            res = item["result"]

            # Summary preview
            summary_preview = res.get("overall_summary", "")[:400]
            st.markdown("**Summary:**")
            st.markdown(summary_preview + ("..." if len(res.get("overall_summary", "")) > 400 else ""))

            # Transcript info
            if "transcript" in res:
                st.caption("Transcript: {} words".format(len(res["transcript"].split())))

            # Validation scores
            scores = res.get("validation_scores", {})
            if scores:
                st.markdown("**Validation Scores:**")
                score_text = " | ".join(
                    "{}: {}/10".format(
                        info["agent_name"].replace(" Agent", ""),
                        info["score"]
                    )
                    for info in scores.values()
                )
                st.caption(score_text)


# ──────────────────────────────────────────────
#  MAIN
# ──────────────────────────────────────────────

def main():
    st.set_page_config(
        page_title="ATLAS",
        page_icon="A",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _inject_css()
    _ensure_session_defaults()

    # Header
    _html(
        '<div class="main-header fade-in">'
        '   <div class="main-title">A T L A S</div>'
        '   <div class="subtitle">Agent-driven Transcription, Learning, Analysis and Summarization</div>'
        '</div>'
    )

    _render_sidebar()

    # Main tabs
    tab_process, tab_history = st.tabs(["Process", "History"])

    # ── PROCESS TAB ──
    with tab_process:

        input_method = st.radio(
            "Select input method",
            ["YouTube URL", "Upload File", "Record Microphone"],
            horizontal=True,
            label_visibility="collapsed",
        )

        st.markdown("")

        # ── YouTube ──
        if input_method == "YouTube URL":
            _html(
                '<div class="glass-container fade-in">'
                '   <div style="font-weight: 600; font-size: 1rem; margin-bottom: 0.3rem;">YouTube Video</div>'
                '   <div style="font-size: 0.8rem; color: rgba(230,237,243,0.4); margin-bottom: 1rem;">'
                '       Paste a lecture URL to transcribe and analyze</div>'
                '</div>'
            )
            url = st.text_input("youtube_url", placeholder="https://www.youtube.com/watch?v=...", label_visibility="collapsed")

            can_process = False
            if url:
                if ("youtube.com" in url) or ("youtu.be" in url):
                    st.success("Valid YouTube URL")
                    can_process = True
                else:
                    st.error("Invalid YouTube URL")

            if can_process and st.button("Process Video", use_container_width=True, type="primary"):
                result = _run_pipeline("youtube", {"youtube_url": url})
                st.session_state.current_result = result
                if result and "error" not in result:
                    _record_history("youtube", result)

        # ── File Upload ──
        elif input_method == "Upload File":
            _html(
                '<div class="glass-container fade-in">'
                '   <div style="font-weight: 600; font-size: 1rem; margin-bottom: 0.3rem;">Upload Audio or Video</div>'
                '   <div style="font-size: 0.8rem; color: rgba(230,237,243,0.4); margin-bottom: 1rem;">'
                '       Supports WAV, MP3, M4A, MP4, AVI, MOV</div>'
                '</div>'
            )
            uploaded = st.file_uploader("file_upload", type=ACCEPTED_FORMATS, label_visibility="collapsed")

            if uploaded:
                col_preview, col_info = st.columns([3, 1])
                with col_preview:
                    if uploaded.type and uploaded.type.startswith("audio"):
                        st.audio(uploaded)
                    elif uploaded.type and uploaded.type.startswith("video"):
                        st.video(uploaded)
                with col_info:
                    file_size = len(uploaded.getvalue()) / (1024 * 1024)
                    st.caption("File: {}".format(uploaded.name))
                    st.caption("Size: {:.1f} MB".format(file_size))

                if st.button("Process File", use_container_width=True, type="primary"):
                    fpath = _save_temp_file(uploaded)
                    result = _run_pipeline("file", {"file_path": fpath})
                    st.session_state.current_result = result
                    if result and "error" not in result:
                        _record_history("file", result)

        # ── Microphone ──
        elif input_method == "Record Microphone":
            from core.audio import MicRecorder

            _html(
                '<div class="glass-container fade-in">'
                '   <div style="font-weight: 600; font-size: 1rem; margin-bottom: 0.3rem;">Microphone Recording</div>'
                '   <div style="font-size: 0.8rem; color: rgba(230,237,243,0.4); margin-bottom: 1rem;">'
                '       Click Start, speak, then click Stop when done</div>'
                '</div>'
            )

            # Initialize recorder in session state
            if "mic_recorder" not in st.session_state:
                st.session_state.mic_recorder = None
            if "mic_recording" not in st.session_state:
                st.session_state.mic_recording = False
            if "mic_audio_ready" not in st.session_state:
                st.session_state.mic_audio_ready = False
            if "mic_file_path" not in st.session_state:
                st.session_state.mic_file_path = None
            if "mic_duration" not in st.session_state:
                st.session_state.mic_duration = 0.0

            col_start, col_stop = st.columns(2)

            # ── Start Button ──
            with col_start:
                start_disabled = st.session_state.mic_recording
                if st.button(
                    "Start Recording" if not st.session_state.mic_recording else "Recording...",
                    use_container_width=True,
                    type="primary",
                    disabled=start_disabled,
                ):
                    recorder = MicRecorder()
                    recorder.start()
                    st.session_state.mic_recorder = recorder
                    st.session_state.mic_recording = True
                    st.session_state.mic_audio_ready = False
                    st.session_state.mic_file_path = None
                    st.session_state.mic_duration = 0.0
                    st.rerun()

            # ── Stop Button ──
            with col_stop:
                stop_disabled = not st.session_state.mic_recording
                if st.button(
                    "Stop Recording",
                    use_container_width=True,
                    type="secondary" if stop_disabled else "primary",
                    disabled=stop_disabled,
                ):
                    recorder = st.session_state.mic_recorder
                    if recorder:
                        duration = recorder.stop()
                        # Save to artifacts
                        os.makedirs(FILE_UPLOAD_DIR, exist_ok=True)
                        from datetime import datetime as dt
                        mic_path = os.path.join(
                            FILE_UPLOAD_DIR,
                            f"mic_{dt.now().strftime('%Y%m%d_%H%M%S')}.wav"
                        )
                        saved = recorder.save(filename=mic_path)
                        st.session_state.mic_recording = False
                        st.session_state.mic_audio_ready = saved is not None
                        st.session_state.mic_file_path = saved
                        st.session_state.mic_duration = duration
                        st.session_state.mic_recorder = None
                        st.rerun()

            # ── Live Recording Indicator ──
            if st.session_state.mic_recording:
                _html(
                    '<div class="glass-container glow-pulse" style="text-align: center; padding: 1.5rem;'
                    ' border-color: rgba(255, 107, 107, 0.3);">'
                    '   <div class="recording-indicator">'
                    '       <div class="recording-dot"></div>'
                    '       <span style="color: #ff6b6b; font-weight: 600; font-size: 0.95rem;'
                    '        letter-spacing: 0.05em;">RECORDING IN PROGRESS</span>'
                    '   </div>'
                    '   <div style="margin-top: 1rem;">'
                    '       <div class="spectrum-bar-container">'
                    '           <div class="spectrum-bar sb-1"></div>'
                    '           <div class="spectrum-bar sb-2"></div>'
                    '           <div class="spectrum-bar sb-3"></div>'
                    '           <div class="spectrum-bar sb-4"></div>'
                    '           <div class="spectrum-bar sb-5"></div>'
                    '           <div class="spectrum-bar sb-6"></div>'
                    '           <div class="spectrum-bar sb-7"></div>'
                    '           <div class="spectrum-bar sb-8"></div>'
                    '           <div class="spectrum-bar sb-9"></div>'
                    '           <div class="spectrum-bar sb-10"></div>'
                    '           <div class="spectrum-bar sb-11"></div>'
                    '           <div class="spectrum-bar sb-12"></div>'
                    '           <div class="spectrum-bar sb-13"></div>'
                    '           <div class="spectrum-bar sb-14"></div>'
                    '           <div class="spectrum-bar sb-15"></div>'
                    '           <div class="spectrum-bar sb-16"></div>'
                    '           <div class="spectrum-bar sb-17"></div>'
                    '           <div class="spectrum-bar sb-18"></div>'
                    '           <div class="spectrum-bar sb-19"></div>'
                    '           <div class="spectrum-bar sb-20"></div>'
                    '       </div>'
                    '   </div>'
                    '   <div style="color: rgba(230,237,243,0.4); font-size: 0.8rem; margin-top: 0.8rem;">'
                    '       Speak clearly into your microphone — click Stop when done</div>'
                    '</div>'
                )

            # ── Audio Ready — Show Preview + Process Button ──
            if st.session_state.mic_audio_ready and st.session_state.mic_file_path:
                mic_path = st.session_state.mic_file_path

                _html(
                    '<div class="glass-container fade-in" style="border-color: rgba(0,212,170,0.2);">'
                    '   <div style="display: flex; align-items: center; justify-content: space-between;">'
                    '       <span style="font-weight: 600; color: #00d4aa;">Recording Captured</span>'
                    '       <span style="color: rgba(230,237,243,0.5); font-size: 0.85rem;">'
                    '           {dur:.1f} seconds</span>'
                    '   </div>'
                    '</div>'.format(dur=st.session_state.mic_duration)
                )

                # Audio player preview
                if os.path.exists(mic_path):
                    st.audio(mic_path, format="audio/wav")

                if st.button("Process Recording", use_container_width=True, type="primary"):
                    result = _run_pipeline("file", {"file_path": mic_path})
                    st.session_state.current_result = result
                    if result and "error" not in result:
                        _record_history("mic", result)
                    # Reset mic state
                    st.session_state.mic_audio_ready = False
                    st.session_state.mic_file_path = None
                    st.session_state.mic_duration = 0.0

        # Show results
        _render_results(st.session_state.current_result)

    # ── HISTORY TAB ──
    with tab_history:
        _render_history()

    # Footer
    _html(
        '<div class="custom-footer">'
        '   <p><strong>ATLAS</strong> — Agent-driven Transcription, Learning, Analysis and Summarization</p>'
        '   <p style="font-size: 0.75rem; margin-top: 0.3rem; color: rgba(230,237,243,0.25);">'
        '       B.Tech AIML Final Year Project — Multi-Agent System (8 Agents)</p>'
        '</div>'
    )


main()
