"""
Local extraction: EasyOCR for images, PyMuPDF for PDFs, Whisper for audio.
No external API calls — fully free and offline.

Audio pipeline (modern methodology):
  1. Decode audio bytes → numpy float32 array at 16kHz (Whisper native)
  2. RMS-based VAD — skip if silence
  3. Whisper transcribe on numpy array (no temp-file path issues)
  4. Segment-level confidence filter (no_speech_prob threshold)
  5. Return rich dict: text, language, duration, segments, vad, confidence
"""
import io
import logging
import os
import tempfile
from typing import Optional

import easyocr
import fitz  # PyMuPDF
import numpy as np
from PIL import Image

from ..config import settings

log = logging.getLogger(__name__)

# ── Lazy singletons ───────────────────────────────────────────────────────────

_ocr_reader: Optional[easyocr.Reader] = None
_whisper_model = None


def _get_ocr_reader() -> easyocr.Reader:
    global _ocr_reader
    if _ocr_reader is None:
        _ocr_reader = easyocr.Reader(["en"], gpu=False)
    return _ocr_reader


def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        try:
            from faster_whisper import WhisperModel
            log.info(f"Loading faster-whisper model: {settings.whisper_model}")
            _whisper_model = WhisperModel(settings.whisper_model, device="cpu", compute_type="int8")
            log.info("faster-whisper model loaded")
        except ImportError:
            raise RuntimeError("faster-whisper not installed. Run: pip install faster-whisper")
    return _whisper_model


# ── Image OCR ─────────────────────────────────────────────────────────────────

def ocr_image(file_bytes: bytes) -> str:
    """Extract text from an image using EasyOCR."""
    reader = _get_ocr_reader()
    img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
    img_array = np.array(img)
    results = reader.readtext(img_array, detail=0, paragraph=True)
    return "\n".join(results).strip()


# ── PDF extraction ────────────────────────────────────────────────────────────

def extract_pdf(file_bytes: bytes) -> str:
    """
    Extract text from PDF using PyMuPDF.
    Falls back to EasyOCR per-page for scanned (image-only) PDFs.
    """
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    log.info(f"PDF: {doc.page_count} pages, {len(file_bytes)} bytes")

    pages_text = []
    for i, page in enumerate(doc):
        text = page.get_text("text").strip()
        log.info(f"  Page {i+1}: {len(text)} chars")
        if text:
            pages_text.append(text)
        else:
            log.info(f"  Page {i+1}: running EasyOCR fallback")
            mat = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=mat)
            ocr_result = ocr_image(pix.tobytes("png"))
            log.info(f"  Page {i+1}: OCR → {len(ocr_result)} chars")
            if ocr_result:
                pages_text.append(ocr_result)

    doc.close()
    result = "\n\n".join(pages_text).strip()
    log.info(f"PDF total: {len(result)} chars")
    return result


# ── Audio transcription (modern pipeline) ────────────────────────────────────

# Silence threshold: RMS below this → no speech
_VAD_RMS_THRESHOLD = 0.002

# Whisper segment confidence threshold: segments with no_speech_prob above this are dropped
_SEGMENT_NOISE_THRESHOLD = 0.55


def _load_wav_direct(file_bytes: bytes) -> np.ndarray:
    """
    Load WAV bytes → float32 mono 16kHz numpy array.
    Uses Python's built-in `wave` module — zero external dependencies, no ffmpeg.
    """
    import wave
    with wave.open(io.BytesIO(file_bytes), "rb") as wf:
        n_channels  = wf.getnchannels()
        sample_width = wf.getsampwidth()
        sample_rate = wf.getframerate()
        raw_bytes   = wf.readframes(wf.getnframes())

    # Decode PCM samples
    if sample_width == 1:
        pcm = np.frombuffer(raw_bytes, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0
    elif sample_width == 2:
        pcm = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    elif sample_width == 4:
        pcm = np.frombuffer(raw_bytes, dtype=np.int32).astype(np.float32) / 2_147_483_648.0
    else:
        raise ValueError(f"Unsupported WAV sample width: {sample_width} bytes")

    # Mix to mono
    if n_channels > 1:
        pcm = pcm.reshape(-1, n_channels).mean(axis=1)

    # Resample to 16 kHz (Whisper's native rate)
    if sample_rate != 16000 and len(pcm) > 0:
        n_target = int(len(pcm) * 16000 / sample_rate)
        if n_target > 0:
            pcm = np.interp(
                np.linspace(0, len(pcm) - 1, n_target),
                np.arange(len(pcm)),
                pcm,
            ).astype(np.float32)

    return pcm.astype(np.float32)


def _load_via_miniaudio(file_bytes: bytes) -> np.ndarray:
    """
    Decode audio using miniaudio — pure-Python C wrapper, zero external deps.
    Supports MP3, OGG Vorbis, FLAC, WAV on all platforms (Windows/Linux/Mac)
    without ffmpeg, sox, or any system codec.
    Always resamples to 16kHz mono float32 in one call.
    """
    import miniaudio
    decoded = miniaudio.decode(
        file_bytes,
        output_format=miniaudio.SampleFormat.SIGNED16,
        nchannels=1,
        sample_rate=16000,
    )
    return np.frombuffer(bytes(decoded.samples), dtype=np.int16).astype(np.float32) / 32768.0


def _load_via_ffmpeg(file_bytes: bytes, filename: str) -> np.ndarray:
    """
    Decode audio via whisper.load_audio → ffmpeg subprocess.
    Works on Render/Linux where ffmpeg is installed. Falls back on Windows.
    """
    import whisper
    suffix = os.path.splitext(filename)[-1].lower() or ".mp3"
    tmp_path = None
    try:
        fd, tmp_path = tempfile.mkstemp(suffix=suffix)
        with os.fdopen(fd, "wb") as f:
            f.write(file_bytes)
            f.flush()
            os.fsync(f.fileno())
        return whisper.load_audio(tmp_path)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try: os.unlink(tmp_path)
            except Exception: pass


def _load_audio_numpy(file_bytes: bytes, filename: str) -> np.ndarray:
    """
    Decode audio bytes → float32 mono 16kHz numpy array.

    Strategy (in priority order):
      1. WAV   → built-in `wave` module (pure Python, no dependencies)
      2. Any   → torchaudio (installed with Whisper/torch, uses WMF on Windows,
                  avcodec on Linux — supports MP3/WAV/FLAC/M4A/OGG)
      3. Any   → whisper.load_audio via ffmpeg (works on Render where ffmpeg is installed)

    Exception variables are saved as strings to avoid Python 3's
    "variable deleted after except block" NameError in the final raise.
    """
    suffix = os.path.splitext(filename)[-1].lower()
    err_wav: str | None = None
    err_miniaudio: str | None = None
    err_ffmpeg: str | None = None

    # ── 1. WAV: pure-Python, zero deps ───────────────────────────────────────
    if suffix in (".wav", ".wave"):
        try:
            return _load_wav_direct(file_bytes)
        except Exception as e:
            err_wav = str(e)
            log.warning(f"Direct WAV decode failed ({err_wav}); trying torchaudio")

    # ── 2. miniaudio — pure-Python, no system deps, supports MP3/OGG/FLAC/WAV ─
    try:
        return _load_via_miniaudio(file_bytes)
    except Exception as e:
        err_miniaudio = str(e)
        log.warning(f"miniaudio decode failed ({err_miniaudio}); trying ffmpeg")

    # ── 3. ffmpeg via whisper.load_audio (guaranteed on Render — ffmpeg in Docker) ─
    try:
        return _load_via_ffmpeg(file_bytes, filename)
    except Exception as e:
        err_ffmpeg = str(e)
        log.warning(f"ffmpeg decode failed ({err_ffmpeg}); all decoders exhausted")

    raise RuntimeError(
        f"Could not decode '{filename}' with any available decoder. "
        f"wav={err_wav or 'n/a'} | miniaudio={err_miniaudio} | ffmpeg={err_ffmpeg}"
    )


def _rms_vad(audio: np.ndarray) -> tuple[bool, float]:
    """
    Simple energy-based VAD.
    Returns (has_speech: bool, rms: float).
    Computes RMS over 100ms frames, keeps the top 10% loudest frames.
    """
    frame_len = 1600   # 100ms at 16kHz
    if len(audio) < frame_len:
        rms = float(np.sqrt(np.mean(audio ** 2)))
        return rms >= _VAD_RMS_THRESHOLD, rms

    frames = [audio[i:i+frame_len] for i in range(0, len(audio) - frame_len, frame_len)]
    frame_rms = [float(np.sqrt(np.mean(f ** 2))) for f in frames]
    # Top 10% loudest frames
    top_n = max(1, len(frame_rms) // 10)
    top_rms = float(np.mean(sorted(frame_rms, reverse=True)[:top_n]))
    return top_rms >= _VAD_RMS_THRESHOLD, top_rms


def transcribe_audio(file_bytes: bytes, filename: str) -> dict:
    """
    Transcribe audio with modern methodology:
      1. Load Whisper model (catches install / download errors)
      2. Decode to numpy via ffmpeg (any format — works on Render where ffmpeg is installed)
      3. RMS VAD — return early on silence
      4. Whisper transcription on numpy array
      5. Segment-level confidence filter
      6. Return rich result dict — NEVER raises; always returns a dict

    Returns:
        {
            "text": str,              # cleaned transcript (empty on failure)
            "language": str,          # detected language code
            "duration_s": float,      # audio duration in seconds
            "segments": list[dict],   # [{start, end, text, confidence}, ...]
            "vad": str,               # "speech" | "silence" | "low_confidence" | "*_error"
            "confidence": float,      # 0.0–1.0 average segment confidence
            "word_count": int,
            "error": str | None,      # human-readable error if something failed
        }
    """
    # ── Step 0: Load Whisper model ────────────────────────────────────────────
    try:
        model = _get_whisper_model()
    except Exception as exc:
        log.error(f"Whisper model load failed: {exc}")
        return {
            "text": "",
            "language": "unknown",
            "duration_s": 0.0,
            "segments": [],
            "vad": "model_error",
            "confidence": 0.0,
            "word_count": 0,
            "error": f"Whisper model unavailable: {exc}",
        }

    # ── Step 1: Decode audio ──────────────────────────────────────────────────
    try:
        audio = _load_audio_numpy(file_bytes, filename)
    except Exception as exc:
        log.error(f"Audio decode failed for {filename}: {exc}")
        return {
            "text": "",
            "language": "unknown",
            "duration_s": 0.0,
            "segments": [],
            "vad": "decode_error",
            "confidence": 0.0,
            "word_count": 0,
            "error": str(exc),
        }

    duration_s = len(audio) / 16000
    log.info(f"Audio loaded: {filename} → {duration_s:.1f}s at 16kHz")

    # ── Step 2: VAD check ─────────────────────────────────────────────────────
    has_speech, rms = _rms_vad(audio)
    log.info(f"VAD: rms={rms:.5f}, has_speech={has_speech}")

    if not has_speech:
        log.info("VAD: silence detected — skipping Whisper")
        return {
            "text": "",
            "language": "unknown",
            "duration_s": duration_s,
            "segments": [],
            "vad": "silence",
            "confidence": 0.0,
            "word_count": 0,
        }

    # ── Step 3: faster-whisper transcription on numpy array ──────────────────
    try:
        segments_gen, info = model.transcribe(
            audio,
            beam_size=5,
            language=None,
            task="transcribe",
            condition_on_previous_text=True,
            vad_filter=False,  # we do our own VAD above
        )
        raw_segments = list(segments_gen)  # consume generator before leaving try block
    except Exception as exc:
        log.error(f"Whisper transcription failed: {exc}")
        return {
            "text": "",
            "language": "unknown",
            "duration_s": duration_s,
            "segments": [],
            "vad": "transcription_error",
            "confidence": 0.0,
            "word_count": 0,
            "error": str(exc),
        }

    detected_lang = info.language or "unknown"
    log.info(f"faster-whisper: language={detected_lang}, {len(raw_segments)} segments")

    # ── Step 4: Segment confidence filter ────────────────────────────────────
    good_segments = []
    for seg in raw_segments:
        no_speech_prob = getattr(seg, "no_speech_prob", 0.0) or 0.0
        if no_speech_prob < _SEGMENT_NOISE_THRESHOLD:
            good_segments.append({
                "start":      round(seg.start, 2),
                "end":        round(seg.end, 2),
                "text":       seg.text.strip(),
                "confidence": round(1.0 - no_speech_prob, 2),
            })

    log.info(f"Segments: {len(raw_segments)} raw → {len(good_segments)} after confidence filter")

    # ── Step 5: Build clean text ──────────────────────────────────────────────
    if good_segments:
        clean_text = " ".join(s["text"] for s in good_segments).strip()
        avg_conf = round(sum(s["confidence"] for s in good_segments) / len(good_segments), 2)
        vad_label = "speech"
    else:
        clean_text = " ".join(seg.text.strip() for seg in raw_segments).strip()
        avg_conf = 0.1
        vad_label = "low_confidence"

    word_count = len(clean_text.split()) if clean_text else 0
    log.info(f"Transcription: {word_count} words, avg_confidence={avg_conf}, vad={vad_label}")

    return {
        "text":       clean_text,
        "language":   detected_lang,
        "duration_s": round(duration_s, 1),
        "segments":   good_segments[:30],   # cap at 30 segments
        "vad":        vad_label,
        "confidence": avg_conf,
        "word_count": word_count,
    }
