

import logging
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse

from app.services.pipeline import create_storyboard

logger = logging.getLogger(__name__)

router = APIRouter()


# ── Page routes ────────────────────────────────────────────────────────

@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    templates = request.app.state.templates
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/result", response_class=HTMLResponse)
async def result_page(request: Request):
    templates = request.app.state.templates
    return templates.TemplateResponse("result.html", {"request": request})


# ── API routes ─────────────────────────────────────────────────────────

@router.post("/api/generate")
async def api_generate(
    request: Request,
    text: str = Form(..., min_length=30, max_length=1000),
    style: str = Form(..., pattern="^(photorealistic|digital_art|cartoon)$"),
):
    """Run the full storyboard pipeline and return JSON.

    Response shape:
      { "scenes": [ { "scene": str, "prompt": str, "image_url": str } ] }
    """
    logger.info("API generate — style=%s, text_length=%d", style, len(text))

    try:
        scenes = await create_storyboard(text, style)
        return JSONResponse({"ok": True, "scenes": scenes, "style": style})
    except Exception as exc:
        logger.exception("Pipeline error")
        return JSONResponse(
            {"ok": False, "error": str(exc)},
            status_code=500,
        )
