\
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional
import tempfile, os, json

from .llm_router import call_llm
from .pptx_builder import build_presentation

app = FastAPI(title="Your Text, Your Style",
              description="Turn bulk text/markdown into a styled PowerPoint using your own template.",
              version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", response_class=HTMLResponse)
def index():
    # Simple link to the frontend
    return """\
<!doctype html>
<html>
  <head><meta charset="utf-8"><title>Your Text, Your Style</title></head>
  <body>
    <p>App is running. Open <a href="/static/index.html">frontend</a>.</p>
  </body>
</html>"""

@app.post("/api/generate")
async def generate(
    text: str = Form(...),
    provider: str = Form(...),
    api_key: str = Form(...),
    guidance: Optional[str] = Form(None),
    template: UploadFile = File(...),
):
    # Save template to a temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(template.filename)[1]) as tmp:
        content = await template.read()
        tmp.write(content)
        template_path = tmp.name

    try:
        # 1) Ask LLM to structure slides
        plan = call_llm(provider=provider, api_key=api_key, user_text=text, guidance=guidance)

        # 2) Build the .pptx using the uploaded template style
        pptx_bytes = build_presentation(template_path, plan)

        # 3) Stream the file back; do not store any secrets or files
        filename = "generated_presentation.pptx"
        headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
        return StreamingResponse(pptx_bytes, headers=headers, media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation")
    finally:
        try:
            os.remove(template_path)
        except Exception:
            pass

@app.post("/api/outline")
async def outline(
    text: str = Form(...),
    provider: str = Form(...),
    api_key: str = Form(...),
    guidance: Optional[str] = Form(None),
):
    # Endpoint for previewing the slide plan (optional enhancement)
    plan = call_llm(provider=provider, api_key=api_key, user_text=text, guidance=guidance)
    return JSONResponse(plan)

# Serve static frontend
from starlette.staticfiles import StaticFiles
static_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
app.mount("/static", StaticFiles(directory=static_dir), name="static")
