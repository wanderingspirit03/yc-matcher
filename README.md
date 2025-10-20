# VC Matcher — Plain‑English Guide

This app helps a founder answer one question fast: “Who are the 5–10 VC partners most likely to care about what I’m building — and what should I say to them?”

It works with either a short description of your company or a PDF pitch deck. In minutes you’ll get: ranked matches, why each partner fits, and a ready‑to‑send intro email you can copy and tweak.

**Who it’s for**
- Founders doing investor research and outreach
- Accelerators and university programs triaging cohorts
- Small VC funds filtering inbound

**What you get**
- Top VC partner matches with a % “fit” score
- Clear evidence chips (stages, geo, thesis, portfolio)
- A short, personalized email draft for each partner

**What you don’t get**
- Spray‑and‑pray lists or scraped emails
- Fabricated facts — the system cites firm pages where available

**Screenshots**
- Landing: docs/screenshots/landing.png
- Matches: docs/screenshots/matches.png
- Details: docs/screenshots/detail.png

**At a Glance (How It Works)**
1) You upload a deck (PDF) or paste a description.  
2) The backend summarizes your input and extracts simple filters (stage, geography, keywords).  
3) It compares that against a curated knowledge base of firms and partners.  
4) It returns your top matches with short reasons and a tailored email for each partner.

The rest of this README explains that flow without deep technical jargon and shows how to run it locally.

**Contents**
- What Happens Under the Hood
- Data and Privacy
- Using The App (Local)
- Configuration (non‑technical)
- Common Questions
- Troubleshooting

**What Happens Under the Hood**
- Orchestration with Agno: The backend uses the Agno framework to run an agentic workflow that parses your input, retrieves the best‑fit firms/partners, and drafts outreach emails in a single, reliable flow.
- Input understanding: The system reads your text or deck and turns it into a short summary and lightweight filters like stage (Seed/Series A), geography (US/Europe), and focus keywords (e.g., fintech, climate). It uses a safe, deterministic text embedding so results don’t change randomly.
- Matching: It compares your summary to two small files of VC info stored in the repo: `data/vc_firms.jsonl` and `data/vc_partners.jsonl`. Each line is a firm or partner profile with thesis, stage, geo, and portfolio examples. The match score blends semantic similarity with simple filter overlap.
- Evidence: For each partner, we show up to four “evidence chips” such as focus areas, stages, geos, and a thesis quote. Where possible, the source URL of that information is included.
- Emails: For each match, we generate a short, human‑sounding intro email (plain text) that references the partner’s focus. This uses your OpenRouter account and a fast model. Guardrails are in place to avoid hypey language and fabrications.
- Known decks shortcut: If you upload the included sample decks (`uber-pitch-deck.pdf`, `Founder-VC-Matcher.pdf`), the system uses pre‑written summaries for instant, predictable results.

**Data and Privacy**
- Your inputs are processed locally first. If you upload a PDF, text is extracted on your machine.  
- Email drafting uses your OpenRouter key to call a model; the prompt includes only the summary, your text, and match context.  
- The VC knowledge base lives in this repository under `data/` — you can open and review it.

**Using The App (Local)**

- Prerequisites: recent Python 3.10+, Node 18+, and an OpenRouter API key.
- Add a file called `.env` in the project root with this line:  
  `OPENROUTER_API_KEY=sk_...`  
  Optional: `OPENROUTER_MODEL_ID=x-ai/grok-4-fast`.

1) Start the backend
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.api.server:app --reload --port 8001
```

2) Start the frontend
```
cd frontend
npm install
npm run dev -- --host --port 8081
```

3) Open the app  
Visit http://localhost:8081 and upload a deck or paste a description.

Notes
- If the backend is on a different port/host, set `VITE_API_BASE_URL` in `frontend/.env` (e.g., `http://localhost:8001`).
- The API provides `/api/health` for a quick status check.

**Configuration (non‑technical)**
- File size: Decks over the default limit (8 MB) are rejected. You can change this by setting `MAX_UPLOAD_MB` in `.env`.
- Email drafts: To turn off LLM‑generated emails, set `EMAILS_LLM_ENABLED=0` in `.env`.
- Results count: Adjust how many firms/partners to consider with `WORKFLOW_FIRM_K` and `WORKFLOW_PARTNER_K`.
- Embedding detail: Leave as is, or change `EMBED_DIM` for experimentation.

**Common Questions**
- What if I don’t have a deck?  
  Paste 2–5 sentences describing the product, customers, current stage, and geography.
- Are emails unique per partner?  
  Yes. We seed the style so each partner’s draft varies and feels personal.
- Where does the data come from?  
  From `data/vc_firms.jsonl` and `data/vc_partners.jsonl`, curated with citations to firm sites where possible.
- Can I export matches?  
  Copy the email text directly. The API also returns a JSON payload if you want to build on it.

**Troubleshooting**
- “Missing OPENROUTER_API_KEY” when starting the backend  
  Add it to `.env` at the project root, then restart the backend.
- “Pitch deck exceeds X MB limit”  
  Compress the PDF or increase `MAX_UPLOAD_MB` in `.env`.
- “Could not extract readable text from the PDF”  
  Upload a text‑based PDF or paste your company description instead.
- Frontend shows no results  
  Ensure the backend is running on port 8001 (or update `VITE_API_BASE_URL`). Check `/api/health` for status.

**Project Structure (for orientation)**
- `src/api/server.py` — Web API that accepts your input and returns matches + emails
- `src/workflows/vc_matcher.py` — Agno‑based agentic workflow for matching and synthesis
- `src/api/transformers.py` — Turns matches into the UI‑friendly cards and email drafts
- `frontend/` — Vite/React app with drag‑and‑drop upload and results UI
- `data/` — Curated firm/partner records used for matching

That’s it — upload, match, and reach out with confidence.
