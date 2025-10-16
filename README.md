# VC Matcher

Founder → VC Matcher pairs startup decks or descriptions with the most relevant venture capital partners. The backend orchestrates an Agno workflow with RAG over curated firm/partner knowledge, while the Vite/React frontend delivers an interactive experience for uploading decks, reviewing matches, and copying ready-to-send outreach emails.

## Highlights

- Deterministic workflow that extracts requirements from founder input and ranks both firms and partners using semantic search on `vc_firms.jsonl` and `vc_partners.jsonl`.
- PDF uploads shortcut to curated markdown for known decks (Uber, Founder VC Matcher) so responses are instant and hallucination-free.
- Personalized partner emails generated concurrently via OpenRouter (`x-ai/grok-4-fast`) for quick, human-sounding outreach.
- React frontend with shadcn/ui components, drag-and-drop deck uploader, and detail drawer for match rationale.

## Screenshots

![Landing screen](docs/screenshots/landing.png)
![Match results](docs/screenshots/matches.png)
![Partner detail drawer](docs/screenshots/detail.png)

## Getting Started

```bash
# Backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.api.server:app --reload --port 8001

# Frontend (from ./frontend)
npm install
npm run dev -- --host --port 8081
```

Set `OPENROUTER_API_KEY` (and optionally `OPENROUTER_MODEL_ID`) in `.env` at the project root. The backend auto-loads environment variables on startup.
