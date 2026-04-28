# ─────────────────────────────────────────────
#  ATLAS — Audio Capture and YouTube Download
# ─────────────────────────────────────────────

import os
import threading
import numpy as np
import sounddevice as sd
import yt_dlp as youtube_dl
from scipy.io.wavfile import write

from config import SAMPLE_RATE, DEFAULT_REC_FILE, YT_AUDIO_TEMPLATE
from .transcription import transcribe_audio


# ─────────────────────────────────────────────
#  Live Microphone Recorder
# ─────────────────────────────────────────────

class MicRecorder:
    """
    Records audio from the microphone in real-time.
    Captures only what you speak — start and stop manually.
    Provides amplitude data for live spectrum visualization.
    """

    def __init__(self, sample_rate=SAMPLE_RATE):
        self.sample_rate = sample_rate
        self.is_recording = False
        self.audio_chunks = []
        self.current_amplitude = 0.0
        self._stream = None

    def start(self):
        """Start recording from the microphone."""
        self.audio_chunks = []
        self.is_recording = True
        self.current_amplitude = 0.0

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            callback=self._audio_callback,
            blocksize=1024,
        )
        self._stream.start()
        print("  [Audio] Recording started...")

    def _audio_callback(self, indata, frames, time_info, status):
        """Called by sounddevice for each audio block."""
        if self.is_recording:
            self.audio_chunks.append(indata.copy())
            # Calculate RMS amplitude for visualization
            self.current_amplitude = float(np.sqrt(np.mean(indata ** 2)))

    def stop(self):
        """Stop recording and return the duration."""
        self.is_recording = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        print("  [Audio] Recording stopped.")

        if not self.audio_chunks:
            return 0.0

        total_samples = sum(chunk.shape[0] for chunk in self.audio_chunks)
        duration = total_samples / self.sample_rate
        print(f"  [Audio] Captured {duration:.1f}s of audio")
        return duration

    def save(self, filename=DEFAULT_REC_FILE):
        """Save recorded audio to a WAV file."""
        if not self.audio_chunks:
            print("  [Audio] Nothing to save.")
            return None

        audio_data = np.concatenate(self.audio_chunks, axis=0)

        # Remove silence from the end (below threshold)
        threshold = 0.005
        # Find last non-silent sample
        abs_audio = np.abs(audio_data.flatten())
        non_silent = np.where(abs_audio > threshold)[0]

        if len(non_silent) > 0:
            last_sound = non_silent[-1]
            # Keep 0.5s of padding after last sound
            padding = int(0.5 * self.sample_rate)
            end_idx = min(last_sound + padding, len(audio_data))
            audio_data = audio_data[:end_idx]

        # Convert to 16-bit WAV
        converted = (audio_data * 32767).astype("int16")
        write(filename, self.sample_rate, converted)

        duration = len(audio_data) / self.sample_rate
        print(f"  [Audio] Saved {duration:.1f}s to {filename}")
        return filename

    def get_amplitude(self):
        """Get current amplitude for spectrum visualization."""
        return self.current_amplitude

    def get_duration(self):
        """Get current recording duration in seconds."""
        if not self.audio_chunks:
            return 0.0
        total_samples = sum(chunk.shape[0] for chunk in self.audio_chunks)
        return total_samples / self.sample_rate


# Legacy function — kept for backward compatibility
def record_audio(duration=5, filename=DEFAULT_REC_FILE):
    """Capture microphone input and save as a 16-bit WAV file."""
    print("  [Audio] Recording started...")
    try:
        raw = sd.rec(
            int(duration * SAMPLE_RATE),
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
        )
        sd.wait()
        converted = (raw * 32767).astype("int16")
        write(filename, SAMPLE_RATE, converted)
        print(f"  [Audio] Recording saved: {filename}")
        return filename
    except Exception as exc:
        print(f"  [Audio] Recording error: {exc}")
        return None


# ─────────────────────────────────────────────
#  YouTube Download + Transcription
# ─────────────────────────────────────────────

def transcribe_youtube(youtube_url, output_dir):
    """
    Download audio from a YouTube URL and transcribe it.
    """
    try:
        print("  [Audio] Downloading YouTube audio...")
        opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(output_dir, YT_AUDIO_TEMPLATE),
            "noplaylist": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
        }
        with youtube_dl.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(youtube_url, download=True)
            fname = ydl.prepare_filename(info)
            fname = fname.replace(".webm", ".mp3").replace(".m4a", ".mp3")

        print(f"  [Audio] Downloaded: {fname}")
        return transcribe_audio(fname), fname

    except Exception as exc:
        raise RuntimeError(f"YouTube transcription failed: {exc}")