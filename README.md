# Dyslexia Detection for Kids

A React + TypeScript app to help screen for possible dyslexia in children using their notes (PDF, DOCX, images, or camera capture). **This is a screening aid only—not a medical diagnosis.**

## Structure

- **frontend/** — React + TypeScript + Vite + shadcn/ui
- **backend/** — Python 3 (FastAPI) API (file upload, PDF/DOCX text extraction, classification)

## Running the app

Scripts use **Python 3** and **pip3**. On Windows, if `python3`/`pip3` are not in PATH, use `py -3` and `py -3 -m pip` instead, or ensure Python 3 is installed and on PATH.

### Option 1: Run both with a script

**Windows (PowerShell):**
```powershell
.\run.ps1
```
Backend opens in a new window; frontend runs in the current window.

**Git Bash / WSL / macOS / Linux:**
```bash
chmod +x run.sh
./run.sh
```
Press Ctrl+C to stop both.

### Option 2: Run manually

**Terminal 1 – backend (Python 3)**
```bash
cd backend
pip3 install -r requirements.txt
python3 -m uvicorn main:app --reload --port 3001
```

**Terminal 2 – frontend**
```bash
cd frontend
npm install
npm run dev
```

- Frontend: http://localhost:5173  
- Backend API: http://localhost:3001  

## Inputs

- **Upload:** PDF, DOCX, or images (PNG, JPEG, WebP)
- **Camera:** Capture a photo of handwritten notes in the app

### OCR note for image analysis

Image and camera analysis now uses OCR via `pytesseract`. Install the Tesseract OCR engine on your system and ensure it is available in PATH.

- Windows: install "Tesseract OCR" and add the install directory (contains `tesseract.exe`) to PATH.
- macOS: `brew install tesseract`
- Ubuntu/Debian: `sudo apt-get install tesseract-ocr`

### OCR debug endpoints

To inspect extracted text directly:

- `POST /api/debug/ocr-upload` (multipart image file)
- `POST /api/debug/ocr-image` (JSON with `imageBase64`)

Both return `has_text`, `char_count`, `word_count`, and `text`.

## Output

- **Classification:** Low / medium / high risk or inconclusive
- **Indicators:** Short list of what was observed (e.g. possible reversals, spacing)
- **Recommendation:** Next-step suggestions (screening is not a diagnosis)

## Tech

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui (Button, Card, Input, Label), Lucide icons
- **Backend:** Python 3, FastAPI, pypdf (PDF text), python-docx (DOCX text), custom text-based classifier in `backend/services/classifier.py` (replace with your own model/API as needed)
