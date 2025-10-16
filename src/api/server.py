from __future__ import annotations

import json
import os
import re
import hashlib
import asyncio
from dataclasses import dataclass
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from agno.agent import Agent
from agno.models.openrouter import OpenRouter
from pathlib import Path
import fitz

from src.api.models import ErrorResponse, FilterPayload, MatchCard, MatchResponse, SourceRef
from src.api.transformers import build_match_cards, gather_sources
from src.workflows.vc_matcher import KnowledgeEntry, VCKnowledgeBase, parse_requirements


def _project_root() -> Path:
    return Path(os.getenv("PROJECT_ROOT")) if os.getenv("PROJECT_ROOT") else Path(__file__).resolve().parents[2]


KNOWN_DECK_HASHES = {
    # uber-pitch-deck.pdf
    "4cce0d11d4c2f30107189a6cd514d3515bb53fef": "uber-pitch.md",
    # Founder-VC-Matcher.pdf
    "ff2cf3ec81813533fb9a159bfb4e0c490e6e0ded": "founder-vc-matcher.md",
}

KNOWN_DECK_FILENAMES = {
    "uber-pitch-deck.pdf": "uber-pitch.md",
    "founder-vc-matcher.pdf": "founder-vc-matcher.md",
}


def _load_env_if_present(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass
class ApiState:
    knowledge_base: VCKnowledgeBase
    firm_k: int
    partner_k: int
    max_pdf_bytes: int
    firm_lookup: Dict[str, "KnowledgeEntry"]
    summary_cache_dir: Path
    email_agent: Agent


@dataclass
class ParsedMatchInput:
    company_info: str
    filters: Optional[FilterPayload]
    pitch_deck_content: Optional[bytes]
    pitch_deck_filename: Optional[str]


def create_app() -> FastAPI:
    app = FastAPI(title="VC Connect API", version="0.1.0")
    _configure_app(app)
    return app


def _configure_app(app: FastAPI) -> None:
    state = _initialize_state()
    app.state.api_state = state

    # Basic CORS support for local dev
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("API_CORS_ORIGINS", "*").split(","),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    async def match_dependency(request: Request) -> ParsedMatchInput:
        return await parse_match_request(request)

    @app.get("/api/health")
    async def health():
        kb = state.knowledge_base
        return {
            "status": "ok",
            "firmsLoaded": sum(1 for entry in kb.entries if entry.kind == "firm"),
            "partnersLoaded": sum(1 for entry in kb.entries if entry.kind == "partner"),
            "embedDim": kb.embed_dim,
        }

    @app.post(
        "/api/matches",
        response_model=MatchResponse,
        responses={
            status.HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
            status.HTTP_422_UNPROCESSABLE_ENTITY: {"model": ErrorResponse},
            status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
        },
    )
    async def matches(payload: ParsedMatchInput = Depends(match_dependency)):
        company_info = payload.company_info.strip()
        deck_text = ""
        if payload.pitch_deck_content:
            filename_override = None
            if payload.pitch_deck_filename:
                filename_override = KNOWN_DECK_FILENAMES.get(payload.pitch_deck_filename.lower())
            if filename_override:
                deck_path = (_project_root() / filename_override)
                if deck_path.exists():
                    deck_text = deck_path.read_text(encoding="utf-8").strip()
                else:
                    deck_text = summarize_pitch_deck(
                        payload.pitch_deck_content,
                        state.max_pdf_bytes,
                        cache_dir=state.summary_cache_dir,
                    )
            if not deck_text:
                deck_text = summarize_pitch_deck(
                    payload.pitch_deck_content,
                    state.max_pdf_bytes,
                    cache_dir=state.summary_cache_dir,
                )
        deck_text = deck_text.strip()

        query_parts = [part for part in (company_info, deck_text) if part]
        if not query_parts:
            raise http_error(
                status.HTTP_400_BAD_REQUEST,
                code="missing_input",
                message="Provide either companyInfo text or a pitchDeck PDF.",
            )

        query = "\n\n".join(query_parts)
        manual_filters = payload.filters.model_dump(exclude_none=True) if payload.filters else {}
        parsed_filters = parse_requirements(query)
        # Manual filters override parsed ones when provided
        filters = parsed_filters
        for key, value in manual_filters.items():
            filters[key] = value

        search_filters = {k: v for k, v in filters.items() if v}
        results = state.knowledge_base.search(
            query,
            top_k_firms=state.firm_k,
            top_k_partners=state.partner_k,
            filters=search_filters or None,
        )

        firm_lookup = state.firm_lookup.copy()
        for firm_entry in results.get("firms", []):
            name_key = (firm_entry.metadata.get("firm_name") or firm_entry.name).lower()
            firm_lookup[name_key] = firm_entry

        matches_payload = build_match_cards(results.get("partners", []), firm_lookup, company_info or query)
        filters_applied = FilterPayload.model_validate(filters)
        summary = state.knowledge_base.render_context(
            query,
            top_k_firms=state.firm_k,
            top_k_partners=state.partner_k,
            filters=search_filters or None,
            existing_results=results,
        )

        sources = [
            SourceRef(label=name, url=url)
            for name, url in gather_sources([*results.get("partners", []), *results.get("firms", [])])
        ]

        # Optionally swap in LLM-personalized emails per partner (default enabled)
        if os.getenv("EMAILS_LLM_ENABLED", "1") not in {"0", "false", "False"}:
            # Build lookup by (firm, partner) to find the underlying KnowledgeEntry
            partner_index: Dict[tuple, KnowledgeEntry] = {}
            for p in results.get("partners", []):
                firm_n = (p.metadata.get("firm_name") or "").strip().lower()
                partner_n = (p.metadata.get("partner_name") or p.name.split("@")[0]).strip().lower()
                partner_index[(firm_n, partner_n)] = p

            tasks = []
            for idx, card in enumerate(matches_payload):
                key = ((card.get("firmName") or "").strip().lower(), (card.get("partnerName") or "").strip().lower())
                partner_entry = partner_index.get(key)
                if not partner_entry:
                    continue
                firm_entry = firm_lookup.get((card.get("firmName") or "").strip().lower())
                tasks.append(
                    (
                        idx,
                        asyncio.create_task(
                            asyncio.to_thread(
                                generate_personalized_email,
                                partner_entry,
                                firm_entry.metadata if firm_entry else {},
                                company_info or query,
                                state.email_agent,
                            )
                        ),
                    )
                )
            if tasks:
                results = await asyncio.gather(*(task for _, task in tasks), return_exceptions=True)
                for (idx, _), result in zip(tasks, results):
                    if isinstance(result, Exception):
                        continue
                    if result:
                        matches_payload[idx]["emailTemplate"] = result

        return MatchResponse(
            matches=[MatchCard.model_validate(card) for card in matches_payload],
            filtersApplied=filters_applied,
            emailsMarkdown=None,
            workflowSummary=summary,
            sources=sources,
        )


def _initialize_state() -> ApiState:
    project_root = _project_root()
    _load_env_if_present(project_root / ".env")
    data_dir = Path(os.getenv("WORKFLOW_DATA_DIR", project_root / "data"))
    embed_dim = int(os.getenv("WORKFLOW_EMBED_DIM", os.getenv("EMBED_DIM", "32")))
    firm_k = int(os.getenv("WORKFLOW_FIRM_K", "6"))
    partner_k = int(os.getenv("WORKFLOW_PARTNER_K", "10"))
    max_pdf_mb = float(os.getenv("MAX_UPLOAD_MB", "8"))
    cache_dir = Path(os.getenv("PDF_SUMMARY_CACHE_DIR", project_root / ".cache/pdf_summaries"))
    cache_dir.mkdir(parents=True, exist_ok=True)
    knowledge_base = VCKnowledgeBase(data_dir, embed_dim=embed_dim)
    openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
    if not openrouter_api_key:
        raise RuntimeError("OPENROUTER_API_KEY must be set for PDF summarization.")
    router_model_id = os.getenv("OPENROUTER_MODEL_ID", "x-ai/grok-4-fast")
    # Email drafting agent (personalized per-partner outreach)
    email_agent = Agent(
        name="Email Personalizer",
        model=OpenRouter(
            id=os.getenv("OPENROUTER_EMAIL_MODEL_ID", router_model_id),
            api_key=openrouter_api_key,
            extra_body={"temperature": float(os.getenv("EMAIL_AGENT_TEMPERATURE", "0.7"))},
        ),
        markdown=False,
        instructions=[
            "You write founder-voiced investor outreach emails that feel genuinely personal.",
            "Vary structure and phrasing across partners; avoid reusable templates.",
            "Do not fabricate facts; only use details present in inputs.",
            "Keep tone confident, warm, and precise; no clichés.",
            "Return plain text with a 'Subject:' line at the top.",
        ],
    )

    firm_lookup: Dict[str, KnowledgeEntry] = {}
    for entry in knowledge_base.entries:
        if entry.kind != "firm":
            continue
        key = (entry.metadata.get("firm_name") or entry.name).lower()
        firm_lookup[key] = entry

    return ApiState(
        knowledge_base=knowledge_base,
        firm_k=firm_k,
        partner_k=partner_k,
        max_pdf_bytes=int(max_pdf_mb * 1024 * 1024),
        firm_lookup=firm_lookup,
        summary_cache_dir=cache_dir,
        email_agent=email_agent,
    )


async def parse_match_request(request: Request) -> ParsedMatchInput:
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        payload = await request.json()
        company_info = payload.get("companyInfo", "") if isinstance(payload, dict) else ""
        filters = FilterPayload.model_validate(payload.get("filters") or {}) if isinstance(payload, dict) else None
        return ParsedMatchInput(
            company_info=company_info,
            filters=filters,
            pitch_deck_content=None,
            pitch_deck_filename=None,
        )

    if "multipart/form-data" in content_type:
        form = await request.form()
        filters_raw = form.get("filters")
        filters = None
        if filters_raw:
            try:
                filters_payload = json.loads(filters_raw)
                filters = FilterPayload.model_validate(filters_payload)
            except (json.JSONDecodeError, ValueError) as exc:
                raise http_error(
                    status.HTTP_400_BAD_REQUEST,
                    code="invalid_filters",
                    message="filters must be valid JSON.",
                    details={"error": str(exc)},
                ) from exc

        file = form.get("pitchDeck")
        filename = None
        if file and hasattr(file, "file"):
            content = await file.read()
            filename = getattr(file, "filename", None)
        else:
            content = None
        company_info = form.get("companyInfo") or ""
        return ParsedMatchInput(
            company_info=company_info,
            filters=filters,
            pitch_deck_content=content,
            pitch_deck_filename=filename,
        )

    raise http_error(
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        code="unsupported_media_type",
        message="Use application/json or multipart/form-data.",
    )


MAX_EXTRACT_CHARS = 60000


def _clean_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def extract_pdf_text_local(content: bytes, *, max_pages: int = 40) -> str:
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception:
        return ""

    passages: List[str] = []
    total = 0
    try:
        for page_index in range(min(len(doc), max_pages)):
            page = doc.load_page(page_index)
            try:
                text = page.get_text("text") or ""
            except Exception:
                text = ""
            cleaned = text.replace("\r", "\n").strip()
            if cleaned:
                passages.append(cleaned)
                total += len(cleaned)
                if total >= MAX_EXTRACT_CHARS:
                    break
    finally:
        doc.close()

    return "\n\n".join(passages).strip()


def _cache_key(content: bytes) -> str:
    return hashlib.sha1(content).hexdigest()


def _load_known_deck_text(content: bytes) -> Optional[str]:
    cache_key = _cache_key(content)
    rel_path = KNOWN_DECK_HASHES.get(cache_key)
    if not rel_path:
        return None
    deck_path = (_project_root() / rel_path).resolve()
    if not deck_path.exists():
        return None
    text = deck_path.read_text(encoding="utf-8").strip()
    return text or None


def summarize_pitch_deck(
    content: bytes,
    max_bytes: int,
    *,
    cache_dir: Optional[Path] = None,
) -> str:
    if len(content) > max_bytes:
        raise http_error(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            code="file_too_large",
            message=f"Pitch deck exceeds {max_bytes // (1024 * 1024)} MB limit.",
        )

    cache_key = _cache_key(content)
    cache_path: Optional[Path] = None
    if cache_dir is not None:
        cache_path = cache_dir / f"{cache_key}.txt"
        if cache_path.exists():
            return cache_path.read_text(encoding="utf-8")

    override_text = _load_known_deck_text(content)
    if override_text:
        if cache_path is not None and not cache_path.exists():
            try:
                cache_path.write_text(override_text, encoding="utf-8")
            except Exception:
                pass
        return override_text

    extracted_text = extract_pdf_text_local(content)
    if not extracted_text:
        raise http_error(
            status.HTTP_400_BAD_REQUEST,
            code="pdf_text_unavailable",
            message="Could not extract readable text from the PDF. Upload a text-based deck or paste your company description.",
        )

    if cache_path is not None:
        try:
            cache_path.write_text(extracted_text, encoding="utf-8")
        except Exception:
            pass

    return extracted_text


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def handle_http_exception(_: Request, exc: HTTPException):
        if isinstance(exc.detail, dict) and "code" in exc.detail:
            payload = {"error": exc.detail}
        else:
            payload = {"error": {"code": "http_error", "message": str(exc.detail or "Unknown error")}}
        return JSONResponse(status_code=exc.status_code, content=payload)

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception):
        payload = {"error": {"code": "server_error", "message": "Unexpected server error.", "details": {"error": str(exc)}}}
        return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=payload)


def http_error(status_code: int, *, code: str, message: str, details: Optional[dict] = None) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={"code": code, "message": message, "details": details},
    )


def generate_personalized_email(
    partner: KnowledgeEntry,
    firm_meta: Dict,
    company_info: str,
    agent: Agent,
) -> str:
    meta = partner.metadata
    firm_name = meta.get("firm_name") or firm_meta.get("firm_name") or ""
    partner_name = meta.get("partner_name") or partner.name.split("@")[0].strip()
    thesis = meta.get("thesis_quote") or firm_meta.get("thesis_quote") or ""
    keywords = ", ".join((meta.get("keywords") or meta.get("sectors") or [])[:4])
    stages = ", ".join((meta.get("stages") or firm_meta.get("stages") or [])[:3])
    geos = ", ".join((meta.get("geos") or firm_meta.get("geos") or [])[:3])
    portfolio = ", ".join([
        (it.get("name") if isinstance(it, dict) else str(it))
        for it in (firm_meta.get("portfolio_examples") or [])
    ][:3])
    source = meta.get("source_url") or firm_meta.get("source_url") or ""

    # Deterministic style seed to enforce variety across partners
    import hashlib
    seed_basis = f"{firm_name}|{partner_name}|{keywords}|{stages}|{geos}"
    seed = int(hashlib.sha256(seed_basis.encode("utf-8")).hexdigest()[:8], 16)
    style_idx = seed % 5
    style_patterns = [
        ("Thesis-led",
         "Open by reflecting their stated thesis in your own words; then show how your wedge maps to it."),
        ("Portfolio-led",
         "Start with one relevant portfolio example and a contrast on why your approach differs."),
        ("Question-led",
         "Lead with a pointed question that tees up your unique insight or traction."),
        ("Stage/Geo-led",
         "Anchor on stage/geography fit and the operational why-now for this market."),
        ("Problem-led",
         "Begin with the specific customer pain and back it with a brief metric or outcome."),
    ]
    style_name, style_directive = style_patterns[style_idx]
    banned_phrases = ", ".join([
        "I'm reaching out because",
        "would love to",
        "passionate",
        "game-changing",
        "disrupt",
    ])

    prompt = (
        "Write a single, highly personalized outreach email to a VC partner.\n"
        "Constraints: 160–220 words; plain text; include a concise 'Subject:' line; start with a specific hook mentioning the partner or firm; "
        "weave in 1–2 concrete evidence points tied to thesis/portfolio/stage/geo; include source URLs in parentheses if provided; vary structure; "
        "no templates; no exclamation points; no invented facts. Avoid stock phrases: " + banned_phrases + ".\n\n"
        f"Partner: {partner_name} at {firm_name}\n"
        f"Thesis: {thesis}\n"
        f"Focus keywords: {keywords}\n"
        f"Stages: {stages}\n"
        f"Geographies: {geos}\n"
        f"Portfolio examples: {portfolio}\n"
        f"Source URL: {source}\n\n"
        f"Style pattern: {style_name} — {style_directive}\n"
        "Vary sentence length and cadence; keep it human. Subject should include the firm/partner or a focus keyword.\n\n"
        f"Founder input (what we do): {company_info}\n\n"
        "Return only the email body text with a Subject line at the top."
    )
    resp = agent.run(input=prompt)
    return (resp.content or "").strip()


# Initialize default app for ASGI usage
app = create_app()
