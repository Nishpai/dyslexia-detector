"""
Dyslexia detection API — Python 3 backend.
"""
import base64
import io
import os
import re
import tempfile
import traceback
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from services.classifier import analyze_text_for_indicators

app = FastAPI(title="Dyslexia Detection API", version="1.0.0")


@app.exception_handler(Exception)
async def catch_all(_request, exc: Exception):
    """Return 500 with full error so we can debug upload failures."""
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc) + "\n\n" + traceback.format_exc()},
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_EXTENSIONS = re.compile(r"\.(pdf|docx?|png|jpe?g|webp)$", re.IGNORECASE)
MAX_FILE_SIZE = 15 * 1024 * 1024  # 15 MB

# Fallback when filename has no extension or is generic (e.g. "image" or "blob")
CONTENT_TYPE_TO_SUFFIX = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/msword": ".doc",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/webp": ".webp",
}

DEFAULT_TESSERACT_WINDOWS_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]


def _allowed_suffix(filename: str | None, content_type: str | None) -> str | None:
    """Return allowed suffix from filename or content-type, or None if not allowed."""
    if filename and ALLOWED_EXTENSIONS.search(filename):
        return Path(filename).suffix.lower()
    if content_type:
        # Strip parameters (e.g. "image/jpeg; charset=utf-8")
        base_type = (content_type or "").split(";")[0].strip().lower()
        return CONTENT_TYPE_TO_SUFFIX.get(base_type)
    return None


def extract_text_from_pdf(file_path: str) -> str:
    from pypdf import PdfReader
    reader = PdfReader(file_path)
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts)


def extract_text_from_docx(file_path: str) -> str:
    from docx import Document
    doc = Document(file_path)
    return "\n".join(p.text for p in doc.paragraphs)


def _configure_tesseract() -> None:
    """Set tesseract_cmd once per import; safe to call repeatedly."""
    import pytesseract
    configured_path = os.environ.get("TESSERACT_CMD", "").strip()
    if configured_path and os.path.exists(configured_path):
        pytesseract.pytesseract.tesseract_cmd = configured_path
        return
    if os.name == "nt":
        for candidate in DEFAULT_TESSERACT_WINDOWS_PATHS:
            if os.path.exists(candidate):
                pytesseract.pytesseract.tesseract_cmd = candidate
                return


def _preprocess_for_ocr(image):
    """
    Return a cleaned, high-contrast greyscale image optimised for Tesseract.
    Steps: RGBA→RGB→L, upscale small images 2×, median denoise,
    contrast & sharpness boost, Otsu-style adaptive threshold.
    """
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps

    # Flatten transparency and convert to greyscale
    if image.mode in ("RGBA", "LA"):
        bg = Image.new("RGB", image.size, (255, 255, 255))
        bg.paste(image, mask=image.split()[-1])
        image = bg
    image = image.convert("L")

    # Upscale so Tesseract has enough pixels (< 1200 px on shortest side → ×2)
    w, h = image.size
    if min(w, h) < 1200:
        scale = max(2, int(1800 / min(w, h)))
        image = image.resize((w * scale, h * scale), Image.LANCZOS)

    # Noise removal (smooth before binary threshold)
    image = image.filter(ImageFilter.MedianFilter(size=3))

    # Boost contrast and sharpness before thresholding
    image = ImageEnhance.Contrast(image).enhance(2.0)
    image = ImageEnhance.Sharpness(image).enhance(2.5)

    # Binarise with Otsu-equivalent auto-threshold via autocontrast + point()
    image = ImageOps.autocontrast(image, cutoff=2)
    image = image.point(lambda p: 255 if p > 140 else 0)

    return image


def _best_ocr_text(image) -> str:
    """
    Run Tesseract with several page-segmentation modes and return the
    candidate that yields the most alphabetic characters.
    """
    import pytesseract

    base_cfg = "--oem 3"
    # PSM modes to try: 6=uniform block, 4=single col, 3=auto, 11=sparse, 13=raw line
    psm_modes = [6, 4, 3, 11]
    candidates = []
    for psm in psm_modes:
        try:
            cfg = f"{base_cfg} --psm {psm}"
            t = pytesseract.image_to_string(image, lang="eng", config=cfg) or ""
            candidates.append(t.strip())
        except Exception:
            pass

    if not candidates:
        return ""

    # Pick the result richest in alphabetic content
    def alpha_score(t: str) -> int:
        return sum(1 for ch in t if ch.isalpha())

    return max(candidates, key=alpha_score)


def extract_text_from_image(file_path: str) -> str:
    try:
        from PIL import Image
        import pytesseract  # noqa: F401 – ensure importable before configuring
        _configure_tesseract()

        with Image.open(file_path) as raw:
            processed = _preprocess_for_ocr(raw)

        text = _best_ocr_text(processed)
        return text
    except Exception:
        return ""


def extract_text_from_image_bytes(raw: bytes) -> str:
    try:
        from PIL import Image
        import pytesseract  # noqa: F401
        _configure_tesseract()

        with Image.open(io.BytesIO(raw)) as img:
            processed = _preprocess_for_ocr(img)

        return _best_ocr_text(processed)
    except Exception:
        return ""


def get_text_from_file(file_path: str, content_type: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(file_path)
    if suffix in (".docx", ".doc"):
        return extract_text_from_docx(file_path)
    if suffix in (".png", ".jpg", ".jpeg", ".webp"):
        return extract_text_from_image(file_path)
    return ""


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "dyslexia-detection-api"}


@app.post("/api/classify/upload")
async def classify_upload(file: UploadFile = File(...)):
    suffix = _allowed_suffix(file.filename, file.content_type)
    if not suffix:
        raise HTTPException(400, "Only PDF, DOCX, or image files (PNG, JPEG, WebP) are allowed")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File too large")

    is_image = suffix in (".png", ".jpg", ".jpeg", ".webp")

    fd = None
    tmp_path = None
    try:
        fd, tmp_path = tempfile.mkstemp(suffix=suffix)
        try:
            os.write(fd, content)
        finally:
            os.close(fd)
            fd = None
        text = get_text_from_file(tmp_path, file.content_type or "")
        return analyze_text_for_indicators(text, is_image)
    except Exception as e:
        detail = str(e) + "\n\n" + traceback.format_exc()
        raise HTTPException(500, detail or "Failed to process file") from e
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


class AnalyzeTextBody(BaseModel):
    text: str


@app.post("/api/classify/analyze-text")
def analyze_text(body: AnalyzeTextBody):
    return analyze_text_for_indicators(body.text, False)


class AnalyzeImageBody(BaseModel):
    imageBase64: str


def _decode_image_base64(data_url_or_base64: str) -> bytes:
    if not data_url_or_base64:
        raise HTTPException(400, "Missing image data")
    data = data_url_or_base64
    if "," in data:
        data = data.split(",", 1)[1]
    try:
        return base64.b64decode(data)
    except Exception as e:
        raise HTTPException(400, "Invalid base64 image data") from e


@app.post("/api/classify/analyze-image")
def analyze_image(body: AnalyzeImageBody):
    raw = _decode_image_base64(body.imageBase64)
    text = extract_text_from_image_bytes(raw)
    return analyze_text_for_indicators(text, True)


@app.post("/api/debug/ocr-image")
def debug_ocr_image(body: AnalyzeImageBody):
    raw = _decode_image_base64(body.imageBase64)
    text = extract_text_from_image_bytes(raw)
    words = re.findall(r"[A-Za-z']+", text)
    alpha = sum(1 for ch in text if ch.isalpha())
    alpha_ratio = round(alpha / max(len(text), 1), 3)
    return {
        "has_text": bool(text.strip()),
        "char_count": len(text),
        "word_count": len(words),
        "alpha_ratio": alpha_ratio,
        "quality": "good" if alpha_ratio > 0.6 else ("fair" if alpha_ratio > 0.35 else "poor"),
        "text": text,
    }


@app.post("/api/debug/ocr-upload")
async def debug_ocr_upload(file: UploadFile = File(...)):
    suffix = _allowed_suffix(file.filename, file.content_type)
    if suffix not in (".png", ".jpg", ".jpeg", ".webp"):
        raise HTTPException(400, "Only image files (PNG, JPEG, WebP) are allowed")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File too large")

    text = extract_text_from_image_bytes(content)
    words = re.findall(r"[A-Za-z']+", text)
    alpha = sum(1 for ch in text if ch.isalpha())
    alpha_ratio = round(alpha / max(len(text), 1), 3)
    return {
        "has_text": bool(text.strip()),
        "char_count": len(text),
        "word_count": len(words),
        "alpha_ratio": alpha_ratio,
        "quality": "good" if alpha_ratio > 0.6 else ("fair" if alpha_ratio > 0.35 else "poor"),
        "text": text,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 3001)))
