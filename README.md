# Pitch Visualizer — From Words to Storyboard

> Turn a short pitch into a visual storyboard — powered by NLP sentence
> segmentation and AI image generation (Hugging Face Stable Diffusion).

---

## Features

- **Narrative Segmentation** — Automatically splits your pitch into 3–6 scenes using NLTK sentence tokenisation.
- **Smart Prompt Engineering** — Enriches each scene with visual details, lighting, camera angle, and emotion. Optionally refines prompts with GPT-4o-mini.
- **AI Image Generation** — Generates storyboard panels using Hugging Face's free Inference API (Stable Diffusion v1.5). Includes in-memory caching, retry logic, and graceful fallback.
- **Beautiful Dark UI** — Responsive single-page app built with TailwindCSS, skeleton loaders, and smooth animations.
- **Regenerate & Download** — One-click regeneration with new visual cues; export the full storyboard as JSON.

---

## Architecture

```
┌────────────────────────────────────────────────────────┐
│                     Browser (SPA)                      │
│  index.html  ─── fetch('/api/generate') ──▶  JSON      │
└──────────────────────┬─────────────────────────────────┘
                       │  POST {text, style}
                       ▼
┌──────────────── FastAPI Server ─────────────────────────┐
│                                                         │
│  routes.py  ──▶  pipeline.py (orchestrator)             │
│                     │                                   │
│         ┌───────────┼───────────────┐                   │
│         ▼           ▼               ▼                   │
│   text_segment   prompt_eng    image_generator          │
│   (NLTK)         (rules/GPT)  (Hugging Face)           │
│                                     │                   │
│                              ┌──────┴──────┐            │
│                              │  Save PNG   │            │
│                              │  to /static │            │
│                              └─────────────┘            │
└─────────────────────────────────────────────────────────┘
```

**Data flow:**

```
User input  ──▶  Segment into scenes (3-6)
            ──▶  Enrich each scene into an image prompt
            ──▶  Generate images via HF API (sequential, rate-limited)
            ──▶  Save PNGs to app/static/generated/
            ──▶  Return JSON array of {scene, prompt, image_url}
```

---

## Project Structure

```
pitch-visualizer/
├── app/
│   ├── main.py                  # FastAPI app factory, static/template mounts
│   ├── config.py                # Env-var config, HF key validation
│   ├── routes.py                # Page routes + JSON API endpoint
│   ├── services/
│   │   ├── text_segmentation.py # NLTK sentence splitting, min/max scene logic
│   │   ├── prompt_engineering.py# Rule-based + optional GPT prompt enrichment
│   │   ├── image_generator.py   # HF Inference API, caching, retries
│   │   └── pipeline.py          # End-to-end orchestration
│   ├── templates/
│   │   ├── index.html           # Single-page app (landing + result views)
│   │   └── result.html          # Fallback redirect page
│   └── static/
│       └── generated/           # Auto-created — saved storyboard PNGs
├── test_hf.py                   # Standalone HF test script
├── requirements.txt
├── .env                         # API keys (not committed)
└── README.md
```

---

## Setup Instructions

### 1. Clone & install

```bash
git clone https://github.com/your-username/pitch-visualizer.git
cd pitch-visualizer
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
```

### 2. Download NLTK data

Happens automatically on first run, but you can pre-download:

```bash
python -c "import nltk; nltk.download('punkt_tab')"
```

### 3. Configure API keys

Create a `.env` file in the **project root** (`pitch-visualizer/.env`) and add your **Hugging Face** token (required) and optionally an OpenAI key for smarter prompt engineering:

```env
HUGGINGFACE_API_KEY=hf_...   # Required — free at huggingface.co/settings/tokens
OPENAI_API_KEY=sk-...        # Optional — enables GPT-4o-mini prompt refinement
```

> Important: `app/.env` will **not** be loaded by default. Keep `.env` at the root level.



### 4. Test image generation

```bash
python test_hf.py
```

You should see a success message and a saved PNG path within 10–30 seconds.

### 5. Run the app

```bash
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000** in your browser.

### 6. Optional: run frontend with Live Server

If you open `index.html` with Live Server (`http://127.0.0.1:5500`), keep the FastAPI backend running on port `8000`.  
The app is configured to send generation requests to `http://127.0.0.1:8000/api/generate` in this case.

---

## Quick Start (Windows)

```powershell
cd C:\Users\rahul\Desktop\pitch-visualizer
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open: **http://127.0.0.1:8000**

---

## Troubleshooting

### 405 Method Not Allowed on `/api/generate`

- Cause: Frontend is served on a different port (for example `5500`) and request goes to the wrong origin.
- Fix: Keep backend running on `127.0.0.1:8000` and call `/api/generate` on that backend origin.

### CORS error from `127.0.0.1:5500` to `127.0.0.1:8000`

- Cause: Cross-origin request blocked by browser policy.
- Fix: Backend includes CORS support for Live Server origins (`localhost:5500` and `127.0.0.1:5500`).

### Hugging Face key not detected

- Cause: `.env` is not in project root.
- Fix: Move/copy env file to `pitch-visualizer/.env` and restart Uvicorn.

---

## How Prompt Engineering Works

Each scene goes through a two-stage enrichment process:

### Stage 1 — Rule-Based Enrichment (always runs)

A deterministic template adds:

| Element       | Example                                    |
|---------------|------------------------------------------- |
| Camera angle  | "cinematic wide-angle shot"                |
| Lighting      | "soft golden-hour lighting"                |
| Emotion       | "conveying determination and focus"        |
| Style suffix  | "digital art, highly detailed, ArtStation" |

### Stage 2 — LLM Refinement (optional, if OpenAI key is set)

GPT-4o-mini rewrites the prompt for more creative, contextual output.
Falls back to Stage 1 automatically on failure.

**Example transformation:**

| Before | After |
|--------|-------|
| "Customer struggled with slow analytics dashboard" | "A frustrated business analyst hunched over a dual-monitor setup displaying a frozen analytics dashboard, loading spinner reflected in their glasses, dim fluorescent office lighting casting blue shadows, cinematic close-up with shallow depth of field, digital art, highly detailed illustration, trending on ArtStation" |

---

## How Image Generation Works

| Feature          | Implementation                                         |
|------------------|--------------------------------------------------------|
| **Provider**     | Hugging Face Inference API (free tier)                 |
| **Model**        | `stabilityai/stable-diffusion-xl-base-1.0` (configurable) |
| **Caching**      | In-memory dict — same prompt returns cached image      |
| **Rate limiting** | 1-second delay before each API call (free-tier safe)  |
| **Retries**      | 3 attempts with exponential back-off (2s, 4s, 8s)     |
| **Storage**      | Saved as PNG in `app/static/generated/` (UUID names)   |
| **Fallback**     | Returns placeholder image on failure                   |

---

## API Reference

### `POST /api/generate`

| Parameter | Type   | Required | Description                              |
|-----------|--------|----------|------------------------------------------|
| `text`    | string | Yes      | Pitch text (30–1000 chars)               |
| `style`   | string | Yes      | `photorealistic`, `digital_art`, `cartoon` |

**Response (200):**

```json
{
  "ok": true,
  "style": "digital_art",
  "scenes": [
    {
      "scene": "Original scene text",
      "prompt": "Enhanced image prompt...",
      "image_url": "/static/generated/abc123.png"
    }
  ]
}
```

---



## Tech Stack

| Layer            | Technology                                   |
|------------------|----------------------------------------------|
| Backend          | Python 3.10+, FastAPI, Uvicorn               |
| NLP              | NLTK (Punkt sentence tokenizer)              |
| Prompt Engine    | Custom rules + OpenAI GPT-4o-mini (optional) |
| Image Generation | Hugging Face Inference API (Stable Diffusion) |
| Frontend         | HTML, TailwindCSS (CDN), Vanilla JS          |
| Templating       | Jinja2                                       |

---

## License

MIT — free for personal and commercial use.
#   p i t c h - v i s u a l i z e r  
 