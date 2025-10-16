"""
Deterministic workflow for a VC-focused RAG agent using Agno Workflows.

The workflow loads firm and partner profiles from JSONL files, retrieves the
most relevant entries for a user query, and synthesizes a response with an
OpenRouter model (`x-ai/grok-4-fast`).
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from agno.agent import Agent
from agno.db.in_memory import InMemoryDb
from agno.models.openrouter import OpenRouter
from agno.workflow.step import Step, StepInput, StepOutput
from agno.workflow.workflow import Workflow

if __package__ in (None, ""):
    import sys

    CURRENT_FILE = Path(__file__).resolve()
    PACKAGE_ROOT = CURRENT_FILE.parents[2]
    if str(PACKAGE_ROOT) not in sys.path:
        sys.path.append(str(PACKAGE_ROOT))
    from src.utils.embeddings import hashed_embedding  # type: ignore
else:
    from ..utils.embeddings import hashed_embedding


def load_env_if_present(env_path: Path) -> None:
    """Populate os.environ with key/value pairs from a simple .env file."""

    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


Vector = List[float]


@dataclass
class KnowledgeEntry:
    """Lightweight representation of a VC firm or partner profile."""

    kind: str
    name: str
    summary: str
    embedding: Vector
    metadata: Dict[str, Any]
    score: float = 0.0


class VCKnowledgeBase:
    """Loads VC firm and partner data and performs similarity search."""

    def __init__(self, base_path: Path, embed_dim: Optional[int] = None) -> None:
        self.base_path = base_path
        self.embed_dim = embed_dim or int(os.getenv("EMBED_DIM", "32"))
        self.entries: List[KnowledgeEntry] = []
        self._load_entries()

    def _load_entries(self) -> None:
        self.entries.extend(self._load_jsonl(self.base_path / "vc_firms.jsonl", kind="firm"))
        self.entries.extend(self._load_jsonl(self.base_path / "vc_partners.jsonl", kind="partner"))

    def _load_jsonl(self, path: Path, kind: str) -> List[KnowledgeEntry]:
        if not path.exists():
            raise FileNotFoundError(f"Missing knowledge source: {path}")

        entries: List[KnowledgeEntry] = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                payload = json.loads(line)
                summary = self._build_summary(payload, kind)
                if not summary:
                    continue
                embedding = self._embed_text(summary)
                # Extract structured fields for better filtering
                stages = (
                    payload.get("investment_stages")
                    if kind == "firm"
                    else payload.get("stages")
                ) or []
                geos = (
                    payload.get("geo_focus")
                    if kind == "firm"
                    else payload.get("geos")
                ) or []
                keywords = (
                    payload.get("thesis_keywords")
                    if kind == "firm"
                    else payload.get("partner_thesis_keywords")
                ) or []

                entries.append(
                    KnowledgeEntry(
                        kind=kind,
                        name=self._entry_name(payload, kind),
                        summary=summary,
                        embedding=embedding,
                        metadata={
                            "hq_country": payload.get("hq_country"),
                            "firm_name": payload.get("firm_name"),
                            "partner_name": payload.get("partner_name"),
                            "thesis_quote": payload.get("thesis_quote") or payload.get("partner_thesis_quote"),
                            "website_url": payload.get("website_url"),
                            "title": payload.get("title"),
                            "source_url": self._first_citation_url(payload),
                            "stages": stages,
                            "geos": geos,
                            "keywords": keywords,
                            "portfolio_examples": payload.get("portfolio_examples"),
                            "email_hint": payload.get("email_hint"),
                            "contact_hint": payload.get("contact_hint"),
                            "linkedin_url": payload.get("linkedin_url"),
                            "sectors": payload.get("sectors"),
                        },
                    )
                )
        return entries

    def _first_citation_url(self, payload: Dict[str, Any]) -> Optional[str]:
        citations = payload.get("citations") or []
        if not isinstance(citations, Sequence):
            return None
        for citation in citations:
            if isinstance(citation, dict) and citation.get("source_url"):
                return citation["source_url"]
        return None

    def _entry_name(self, payload: Dict[str, Any], kind: str) -> str:
        if kind == "firm":
            return payload.get("firm_name") or "Unknown firm"
        firm = payload.get("firm_name")
        partner = payload.get("partner_name") or "Unknown partner"
        return f"{partner} @ {firm}" if firm else partner

    def _build_summary(self, payload: Dict[str, Any], kind: str) -> str:
        if kind == "firm":
            keywords = ", ".join(payload.get("thesis_keywords", []))
            stages = ", ".join(payload.get("investment_stages", []))
            geos = ", ".join(payload.get("geo_focus", []))
            thesis = payload.get("thesis_quote") or ""
            check_size = payload.get("check_size_hint") or "N/A"
            portfolio = ", ".join(p["name"] for p in payload.get("portfolio_examples", []) if p.get("name"))
            lines = [
                f"Firm: {payload.get('firm_name')}",
                f"HQ: {payload.get('hq_country')}",
                f"Stages: {stages}",
                f"Geographies: {geos}",
                f"Keywords: {keywords}",
                f"Check size hint: {check_size}",
                f"Representative portfolio: {portfolio or 'Unknown'}",
                f"Thesis: {thesis}",
            ]
            return "\n".join(line for line in lines if line and "None" not in line)

        keywords = ", ".join(payload.get("partner_thesis_keywords", []))
        sectors = ", ".join(payload.get("sectors", []))
        geos = ", ".join(payload.get("geos", []))
        stages = ", ".join(payload.get("stages", []))
        thesis = payload.get("partner_thesis_quote") or ""
        bio = payload.get("bio_snippet") or ""
        lines = [
            f"Partner: {payload.get('partner_name')}",
            f"Firm: {payload.get('firm_name')}",
            f"Title: {payload.get('title')}",
            f"Focus sectors: {sectors}",
            f"Geographies: {geos}",
            f"Stages: {stages}",
            f"Keywords: {keywords}",
            f"Bio: {bio}",
            f"Thesis: {thesis}",
        ]
        return "\n".join(line for line in lines if line and "None" not in line)

    def _embed_text(self, text: str) -> Vector:
        return hashed_embedding(text, dim=self.embed_dim)

    def _cosine_similarity(self, vec_a: Vector, vec_b: Vector) -> float:
        return sum(a * b for a, b in zip(vec_a, vec_b))

    def search(
        self,
        query: str,
        *,
        top_k_firms: int = 4,
        top_k_partners: int = 4,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, List[KnowledgeEntry]]:
        if not query:
            return {"firms": [], "partners": []}

        query_vec = self._embed_text(query)
        ranked: List[Tuple[float, KnowledgeEntry]] = []
        for entry in self.entries:
            base = self._cosine_similarity(query_vec, entry.embedding)
            boost = self._filter_score(entry, filters or {})
            ranked.append((0.6 * base + 0.4 * boost, entry))
        ranked.sort(key=lambda item: item[0], reverse=True)

        firms: List[KnowledgeEntry] = []
        partners: List[KnowledgeEntry] = []
        for score, entry in ranked:
            if entry.kind == "firm" and len(firms) < top_k_firms:
                firms.append(self._with_score(entry, score))
            elif entry.kind == "partner" and len(partners) < top_k_partners:
                partners.append(self._with_score(entry, score))
            if len(firms) >= top_k_firms and len(partners) >= top_k_partners:
                break

        return {"firms": firms, "partners": partners}

    def _filter_score(self, entry: KnowledgeEntry, filters: Dict[str, Any]) -> float:
        if not filters:
            return 0.0
        score = 0.0
        denom = 0.0
        # Stages
        if filters.get("stages"):
            denom += 1
            overlap = _overlap(entry.metadata.get("stages", []), filters["stages"])  # type: ignore
            score += overlap
        # Geos
        if filters.get("geos"):
            denom += 1
            score += _overlap(entry.metadata.get("geos", []), filters["geos"])  # type: ignore
        # Keywords
        if filters.get("keywords"):
            denom += 1
            score += _overlap(entry.metadata.get("keywords", []), filters["keywords"])  # type: ignore
        return (score / denom) if denom else 0.0

    def render_context(
        self,
        query: str,
        *,
        top_k_firms: int = 4,
        top_k_partners: int = 4,
        filters: Optional[Dict[str, Any]] = None,
        existing_results: Optional[Dict[str, List[KnowledgeEntry]]] = None,
    ) -> str:
        results = existing_results or self.search(
            query,
            top_k_firms=top_k_firms,
            top_k_partners=top_k_partners,
            filters=filters,
        )
        if not results["firms"] and not results["partners"]:
            return "No relevant firms or partners were retrieved for this query."

        lines = [f"User query: {query.strip()}".strip()]
        if results["firms"]:
            lines.append("## Firms")
            for idx, entry in enumerate(results["firms"], start=1):
                lines.extend(self._format_entry(idx, entry))
        if results["partners"]:
            lines.append("## Partners")
            for idx, entry in enumerate(results["partners"], start=1):
                lines.extend(self._format_entry(idx, entry))
        return "\n".join(lines)

    def build_retrieval_executor(
        self,
        *,
        top_k_firms: int = 4,
        top_k_partners: int = 4,
    ):
        def _executor(step_input: StepInput) -> StepOutput:
            query = str(step_input.input or "").strip()
            context = self.render_context(
                query=query,
                top_k_firms=top_k_firms,
                top_k_partners=top_k_partners,
            )
            return StepOutput(content=context)

        return _executor

    def _with_score(self, entry: KnowledgeEntry, score: float) -> KnowledgeEntry:
        return KnowledgeEntry(
            kind=entry.kind,
            name=entry.name,
            summary=entry.summary,
            embedding=entry.embedding,
            metadata=entry.metadata,
            score=round(score, 4),
        )

    def _format_entry(self, idx: int, entry: KnowledgeEntry) -> List[str]:
        score_str = f"{entry.score:.3f}"
        lines = [
            f"{idx}. {entry.name} (score {score_str})",
        ]
        synopsis = entry.summary.splitlines()
        lines.extend(f"   {line}" for line in synopsis[:6])
        if entry.metadata.get("source_url"):
            lines.append(f"   Source: {entry.metadata['source_url']}")
        return lines


# --- Simple, deterministic requirement parsing and helpers ---

CLIMATE_TERMS = {
    "climate", "climate-tech", "climatetech", "sustainability", "planet positive",
    "energy", "renewable", "clean", "cleantech", "carbon", "decarbon", "mobility",
    "storage", "grid", "heat", "hydrogen", "ev", "battery",
}

SERIES_STAGES = {
    "pre-seed": "Pre-Seed",
    "preseed": "Pre-Seed",
    "seed": "Seed",
    "series a": "Series A",
    "series b": "Series B",
    "growth": "Growth",
}

EUROPE_TERMS = {"europe", "uk", "dach", "cee", "european"}


def _normalize(s: str) -> str:
    return s.lower().strip()


def parse_requirements(message: str) -> Dict[str, Any]:
    """Extract coarse filters from the user message deterministically.

    Returns keys: stages, geos, keywords
    """
    m = _normalize(message)
    stages = set()
    for k, v in SERIES_STAGES.items():
        if k in m:
            stages.add(v)

    geos = set()
    for term in EUROPE_TERMS:
        if term in m:
            # Normalize to our JSONL geo tokens
            if term == "uk":
                geos.update({"UK", "United Kingdom", "Europe"})
            elif term in {"dach", "cee"}:
                geos.update({term.upper(), "Europe"})
            else:
                geos.add("Europe")

    keywords = set()
    for t in CLIMATE_TERMS:
        if t in m:
            keywords.add("climate")
            # Add supportive tokens frequently seen in the data
            keywords.update({"planet positive", "deep tech", "industrial automation"})

    return {
        "stages": sorted(stages) if stages else None,
        "geos": sorted(geos) if geos else ["Europe"],
        "keywords": sorted(keywords) if keywords else None,
    }


def _overlap(a: Sequence[str], b: Sequence[str]) -> float:
    if not a or not b:
        return 0.0
    a_norm = {x.lower() for x in a}
    b_norm = {x.lower() for x in b}
    inter = len(a_norm & b_norm)
    return inter / max(1, len(b_norm))


def _serialize_results(results: Dict[str, List[KnowledgeEntry]]) -> Dict[str, Any]:
    def ser(entry: KnowledgeEntry) -> Dict[str, Any]:
        return {
            "kind": entry.kind,
            "name": entry.name,
            "summary": entry.summary,
            "score": entry.score,
            "metadata": entry.metadata,
        }

    return {
        "firms": [ser(e) for e in results.get("firms", [])],
        "partners": [ser(e) for e in results.get("partners", [])],
    }


def build_workflow(
    project_root: Path,
    *,
    data_dir: Optional[Path] = None,
    embed_dim: Optional[int] = None,
    firm_k: int = 4,
    partner_k: int = 4,
) -> Workflow:
    """Instantiate the VC workflow with deterministic retrieval + synthesis."""

    env_path = project_root / ".env"
    load_env_if_present(env_path)

    knowledge_path = data_dir or (project_root / "data")
    if not knowledge_path.exists():
        raise FileNotFoundError(f"Knowledge directory not found: {knowledge_path}")

    knowledge_base = VCKnowledgeBase(knowledge_path, embed_dim=embed_dim)
    db = InMemoryDb()

    # Step 1: Parse requirements from the user query
    def parse_executor(step_input: StepInput) -> StepOutput:
        query = str(step_input.input or "")
        filters = parse_requirements(query)
        return StepOutput(content={"query": query, "filters": filters})

    parse_step = Step(name="Parse Requirements", executor=parse_executor)

    # Step 2: Retrieve, using filters from step 1
    def retrieve_executor(step_input: StepInput) -> StepOutput:
        payload = step_input.previous_step_content or {}
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except Exception:
                payload = {"query": str(step_input.input or ""), "filters": None}
        query = payload.get("query") or str(step_input.input or "")
        filters = payload.get("filters")
        results = knowledge_base.search(query, top_k_firms=firm_k, top_k_partners=partner_k, filters=filters)
        markdown = knowledge_base.render_context(
            query,
            top_k_firms=firm_k,
            top_k_partners=partner_k,
            filters=filters,
            existing_results=results,
        )
        return StepOutput(content={"query": query, "filters": filters, "results": _serialize_results(results), "markdown": markdown})

    retrieval_step = Step(name="Retrieve VC Knowledge", executor=retrieve_executor)

    analyst_agent = Agent(
        name="VC Analyst",
        model=OpenRouter(id="x-ai/grok-4-fast"),
        markdown=True,
        instructions=[
            "You are a venture capital research analyst.",
            "Use the provided context to recommend firms and partners.",
            "Highlight why each recommendation fits the query.",
            "Surface any data gaps or assumptions.",
            "Keep the tone professional and concise.",
        ],
    )

    def synthesis_executor(step_input: StepInput) -> StepOutput:
        payload = step_input.previous_step_content or {}
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except Exception:
                payload = {"markdown": str(step_input.previous_step_content or ""), "results": None}
        query = payload.get("query") or str(step_input.input or "")
        context = payload.get("markdown") or knowledge_base.render_context(
            query,
            top_k_firms=firm_k,
            top_k_partners=partner_k,
            filters=payload.get("filters"),
        )
        results = payload.get("results")
        prompt = (
            "Synthesize a response for the venture capital inquiry below.\n\n"
            f"User query:\n{query or 'No user query provided'}\n\n"
            f"Retrieved context:\n{context}\n\n"
            "Instructions:\n"
            "1. Summarize the top firm matches with key thesis signals.\n"
            "2. Map relevant partners and explain the match.\n"
            "3. Call out missing information required for diligence, if any.\n"
            "4. End with next actions the user can take.\n"
        )
        response = analyst_agent.run(prompt)
        return StepOutput(
            content={
                "markdown": response.content,
                "results": results,
                "query": query,
                "filters": payload.get("filters"),
            }
        )

    synthesis_step = Step(
        name="Synthesize Recommendation",
        executor=synthesis_executor,
    )

    # Step 4: Draft ready-to-send intro emails for top partners
    def email_executor(step_input: StepInput) -> StepOutput:
        payload = step_input.previous_step_content or {}
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except Exception:
                payload = {"results": None, "markdown": str(step_input.previous_step_content or "")}
        results = payload.get("results") or {}
        query = payload.get("query") or ""
        emails_prompt = (
            "You are an investor relations assistant. Based on the matched partners, draft two slightly longer, "
            "warm, founder‑voiced intro email templates per partner that show personality while staying professional. "
            "Use firm/partner thesis signals and weave in 1–2 specific evidence points with inline citations from the provided source URLs. "
            "Aim for 160–200 words per email. Include a short, specific subject line per variant.\n\n"
            "Style & structure:\n"
            "- Hook in the first sentence with something specific to the partner/firm.\n"
            "- What we do + why now (1–2 sentences).\n"
            "- Traction or insight (if present in founder input).\n"
            "- Why you: tie directly to thesis/portfolio keywords.\n"
            "- Single clear CTA for a 15–20 minute intro next week.\n"
            "Tone: confident, warm, plain language, light personality, no hype or clichés, no exclamation points. Do not fabricate facts.\n\n"
            f"Founder pitch or description: {query}\n\n"
            f"Matched results (JSON):\n{json.dumps(results, ensure_ascii=False)}\n\n"
            "Output as clean Markdown grouped by partner. For each partner, include: 'Subject A:', 'Email A:', 'Subject B:', 'Email B:'. "
            "Where you cite a thesis or portfolio example, include the source URL in parentheses."
        )
        resp = analyst_agent.run(emails_prompt)
        return StepOutput(
            content={
                "markdown": resp.content,
                "results": results,
                "query": query,
                "filters": payload.get("filters"),
            }
        )

    email_step = Step(name="Draft Intro Emails", executor=email_executor)

    return Workflow(
        name="VC RAG Workflow",
        description="Retrieval-augmented workflow for matching founders with VC firms and partners.",
        db=db,
        steps=[parse_step, retrieval_step, synthesis_step, email_step],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the VC RAG workflow against a query.")
    parser.add_argument(
        "query",
        type=str,
        help="Founder pitch, sector focus, or diligence question to research.",
    )
    parser.add_argument(
        "--firm-k",
        type=int,
        default=4,
        help="Number of firm profiles to surface from retrieval.",
    )
    parser.add_argument(
        "--partner-k",
        type=int,
        default=4,
        help="Number of partner profiles to surface from retrieval.",
    )
    parser.add_argument(
        "--embed-dim",
        type=int,
        default=None,
        help="Override embedding dimension for hashed embeddings.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[2]
    workflow = build_workflow(
        project_root,
        data_dir=project_root / "data",
        embed_dim=args.embed_dim,
        firm_k=args.firm_k,
        partner_k=args.partner_k,
    )
    # Show step details since we now produce structured outputs across steps
    workflow.print_response(input=args.query, markdown=True, show_step_details=True)


if __name__ == "__main__":
    main()
