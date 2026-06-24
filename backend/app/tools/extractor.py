"""
Local extraction: EasyOCR for images, PyMuPDF for PDFs, Whisper for audio.
No external API calls — fully free and offline.
"""
import io
import os
import tempfile
from typing import Optional

import easyocr
import fitz  # PyMuPDF
import numpy as np
from PIL import Image

from ..config import settings

# Lazy singletons — loaded once on first use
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
            import whisper
            _whisper_model = whisper.load_model(settings.whisper_model)
        except ImportError:
            raise RuntimeError("openai-whisper is not installed. Run: pip install openai-whisper")
    return _whisper_model


def ocr_image(file_bytes: bytes) -> str:
    """Extract text from an image using EasyOCR."""
    reader = _get_ocr_reader()
    img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
    img_array = np.array(img)
    results = reader.readtext(img_array, detail=0, paragraph=True)
    return "\n".join(results).strip()


def extract_pdf(file_bytes: bytes) -> str:
    """
    Extract text from a PDF using PyMuPDF.
    Falls back to EasyOCR page-by-page for scanned (image-only) PDFs.
    """
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    pages_text = []
    for page in doc:
        text = page.get_text("text").strip()
        if text:
            pages_text.append(text)
        else:
            # Scanned page — render as image and OCR
            mat = fitz.Matrix(2, 2)  # 2x scale for better OCR
            pix = page.get_pixmap(matrix=mat)
            img_bytes = pix.tobytes("png")
            pages_text.append(ocr_image(img_bytes))
    doc.close()
    return "\n\n".join(pages_text).strip()


def transcribe_audio(file_bytes: bytes, filename: str) -> str:
    """Transcribe audio using local OpenAI Whisper model."""
    model = _get_whisper_model()
    suffix = os.path.splitext(filename)[-1] or ".mp3"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
    try:
        result = model.transcribe(tmp_path, fp16=False)
        return result["text"].strip()
    finally:
        os.unlink(tmp_path)
