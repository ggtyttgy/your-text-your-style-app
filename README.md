# Your Text, Your Style — Auto‑Generate a Presentation

Turn bulk text or markdown into a fully formatted PowerPoint that matches an uploaded template's look & feel. Bring your own LLM API key (OpenAI, Anthropic, or Gemini). We never store keys, text, or files.

## Features
- Paste long-form text or markdown
- Optional one-line guidance (e.g., “investor pitch deck”, “research summary”)
- Upload a `.pptx` or `.potx` template/presentation
- App infers slide structure via your chosen LLM and applies the template’s layouts, fonts, colors
- Reuses **only** images already inside the template (no AI image generation)
- Downloads a new `.pptx`

## Quickstart (Local)

```bash
git clone <this repo>
cd your-text-your-style-app
python -m venv .venv && source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/static/index.html

> **Privacy**: API keys are posted only for the current request and never logged or stored. Uploaded files are processed in temp storage and immediately deleted after the response.

## Deploy (Render free plan)

1. Fork this repo.
2. In Render, create a new Web Service from the repo and choose the provided `render.yaml` (or keep the defaults):
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Hit the live URL → `/static/index.html`

## How it works

### Parsing & Mapping Text → Slides
We prompt the LLM to return a strict JSON outline: slide titles, scannable bullets, and optional speaker notes. The prompt encourages 5–15 slides (unless guidance suggests otherwise) and to **not invent facts**. If JSON parsing fails, we fall back to a single slide with a concise summary to avoid failure.

- `app/llm_router.py` uses [LiteLLM](https://github.com/BerriAI/litellm) to call your chosen provider’s model (e.g., `gpt-4o-mini`, `claude-3-5-haiku`, `gemini-1.5-flash`) using **your** API key passed per request.

### Applying Template Visual Style & Assets
We load the uploaded `.pptx/.potx` with `python-pptx`:
- Create the new presentation from the **same template** to inherit master slides, theme colors, and fonts.
- For each slide in the outline, we pick a “title + content” layout (heuristic) and insert title + bullets into placeholders so the template’s typography applies.
- We extract existing images from the template file and optionally place them decoratively on alternating slides. No new images are generated.
- Speaker notes (if present in the LLM outline) are added to each slide’s notes pane.

Limitations: Exact placement of brand imagery and complex custom layouts cannot always be inferred. We prefer placeholder-based insertion so the deck remains faithful to the template.

## API

### `POST /api/outline`
Form fields: `text`, `provider` (`openai|anthropic|gemini`), `api_key`, optional `guidance`  
Returns: JSON outline for preview.

### `POST /api/generate`
Form fields: `text`, `provider`, `api_key`, optional `guidance`, and file `template` (`.pptx|.potx`)  
Returns: `.pptx` file download.

## Configuration
- Add/adjust models in `app/llm_router.py` `SUPPORTED` mapping.
- We deliberately **do not** store or log API keys or uploaded content.
- Reasonable file size limits can be added via a reverse proxy or FastAPI request limits.

## Repo Structure
```
your-text-your-style-app/
├─ app/
│  ├─ main.py            # FastAPI app + endpoints
│  ├─ llm_router.py      # Provider-agnostic LLM routing via LiteLLM
│  └─ pptx_builder.py    # Template-based PowerPoint generation (python-pptx)
├─ frontend/
│  └─ index.html         # Minimal vanilla UI
├─ requirements.txt
├─ render.yaml           # One-click Deploy on Render
├─ Dockerfile            # Optional container build
├─ LICENSE               # MIT
└─ README.md
```

## Roadmap / Extras
- Preview slides before download via `/api/outline` (already exposed) + mini renderer.
- Robust error handling & retries for provider timeouts.
- More layout heuristics (title-only, two-content, section breaks).
- Provider dropdown → model dropdown.
- File size / rate limits.
- Optional: Common “use case” presets (Sales, Research, Investor, etc.).

---

**Contributing**: PRs welcome.  
**License**: MIT
