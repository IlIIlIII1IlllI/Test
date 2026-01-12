from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import json

from .pbn.settings import Settings
from .pbn.pipeline import process_image_to_result

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="Paint-by-Numbers (Python Port)", version="0.2")

app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse((FRONTEND_DIR / "index.html").read_text(encoding="utf-8"))


@app.post("/api/process")
async def process(
    image: UploadFile = File(...),
    settings_json: str = Form(...),
    output_profile: str = Form("full"),
):
    raw = await image.read()
    settings = Settings.from_dict(json.loads(settings_json))
    profile = settings.get_profile(output_profile)
    result = process_image_to_result(raw, settings, profile)
    return JSONResponse(result)
