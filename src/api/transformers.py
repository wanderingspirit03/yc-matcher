from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
import hashlib

from src.workflows.vc_matcher import KnowledgeEntry


def clamp(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(upper, value))


def score_to_percent(score: float) -> int:
    """Convert cosine-like score [-1, 1] to 0-100 scale."""
    normalized = (score + 1.0) / 2.0
    return int(round(clamp(normalized * 100.0)))


def slugify(parts: Sequence[str]) -> str:
    text = "-".join(part for part in parts if part)
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-")


def portfolio_names(firm_meta: Optional[Dict[str, Any]]) -> List[str]:
    portfolio = (firm_meta or {}).get("portfolio_examples") or []
    names = []
    for item in portfolio:
        if isinstance(item, dict):
            name = item.get("name")
        else:
            name = item
        if name:
            names.append(str(name))
    return names


def gather_sources(entries: Iterable[KnowledgeEntry]) -> List[Tuple[str, str]]:
    seen = set()
    sources: List[Tuple[str, str]] = []
    for entry in entries:
        url = entry.metadata.get("source_url")
        if not url:
            continue
        key = (entry.name, url)
        if key in seen:
            continue
        seen.add(key)
        sources.append((entry.name, url))
    return sources


def build_evidence(partner: KnowledgeEntry, firm_meta: Optional[Dict]) -> List[str]:
    chips: List[str] = []
    meta = partner.metadata
    focus_tokens = meta.get("keywords") or meta.get("sectors")
    if focus_tokens:
        chips.append(f"Focus: {', '.join(focus_tokens[:3])}")
    stages = meta.get("stages")
    if stages:
        chips.append(f"Stages: {', '.join(stages[:3])}")
    geos = meta.get("geos") or (firm_meta or {}).get("geos")
    if geos:
        chips.append(f"Geography: {', '.join(geos[:3])}")
    thesis = meta.get("thesis_quote") or (firm_meta or {}).get("thesis_quote")
    if thesis:
        chips.append(f"Thesis: {thesis}")

    return chips[:4]


def _clean_oneliner(text: str, *, fallback: str) -> str:
    """Create a short, human-friendly one‑liner from arbitrary input.

    Heuristics:
    - Drop obvious template/guide text.
    - Take the first declarative sentence <= ~28 words.
    - Remove section labels like "Sector:", "Product:", etc.
    - Fall back to provided default if nothing usable.
    """

    raw = (text or "").strip()
    if not raw:
        return fallback

    lower = raw.lower()
    if any(tok in lower for tok in ["template", "guide", "this document is a template", "no particular startup"]):
        return fallback

    # Remove common labels and markdown noise
    cleaned = re.sub(r"\*\*[^:]+:\*\*\s*", "", raw)  # **Label:**
    cleaned = re.sub(r"(?mi)^(sector|product|traction|target customer|geography|fundraising stage|climate positioning)\s*:\s*", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Take the first sentence-like chunk
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    candidate = parts[0] if parts else cleaned
    # Trim overly long candidates
    words = candidate.split()
    if len(words) > 28:
        candidate = " ".join(words[:28]).rstrip(",;:—- ") + "..."
    # Avoid tautologies like "the pitch deck is..."
    if any(x in candidate.lower() for x in ["pitch deck", "template", "guide"]):
        return fallback
    return candidate


def _subject_line(firm_name: str, partner_first: str, focus_phrase: str) -> str:
    # Short and personal subject; no salesy fluff
    if firm_name and partner_first:
        return f"Intro: {focus_phrase} × {firm_name}"
    if firm_name:
        return f"Intro: Potential fit with {firm_name}"
    return "Intro: Quick connection"


def build_email_template(
    partner: KnowledgeEntry,
    firm_meta: Optional[Dict[str, Any]],
    company_info: str,
) -> str:
    partner_name = partner.metadata.get("partner_name") or partner.name.split("@")[0].strip()
    first_name = partner_name.split()[0]
    firm_name = partner.metadata.get("firm_name") or (firm_meta or {}).get("firm_name") or "your firm"
    focus_terms = partner.metadata.get("keywords") or partner.metadata.get("sectors") or []
    focus_phrase = ", ".join(focus_terms[:2]) if focus_terms else "what you're investing in"
    portfolio = portfolio_names(firm_meta)
    portfolio_token = portfolio[0] if portfolio else None

    # Build a concise, natural oneliner from founder input
    fallback_oneliner = "We're building a product that improves outcomes in this space."
    oneliner = _clean_oneliner(company_info, fallback=fallback_oneliner)

    # Deterministic variation seed
    seed_key = f"{firm_name}|{partner_name}|{oneliner}"
    seed = int(hashlib.sha256(seed_key.encode("utf-8")).hexdigest()[:8], 16)
    pick = lambda items: items[seed % len(items)] if items else ""

    # Vary subject, opening, CTA
    subject = pick([
        _subject_line(firm_name, first_name, focus_phrase),
        f"{focus_phrase.title()} — quick intro?",
        f"{firm_name}: idea you may like",
    ])

    use_given = bool(portfolio_token)
    openings = [
        (
            f"Given {firm_name}'s investments like {portfolio_token}, what we're building feels aligned."
            if use_given
            else f"Your work around {focus_phrase} seems aligned with what we're building."
        ),
        (
            f"{first_name}, I noticed your thesis on {', '.join((partner.metadata.get('keywords') or [])[:2]) or focus_phrase}."
            " I think our approach meaningfully overlaps."
        ),
        (
            f"We’re heads‑down on something that touches {focus_phrase}; your POV at {firm_name} resonated."
        ),
    ]
    opening = pick(openings)

    # Enrich with stages/geos/thesis if present
    stages = partner.metadata.get("stages") or (firm_meta or {}).get("stages") or []
    geos = partner.metadata.get("geos") or (firm_meta or {}).get("geos") or []
    thesis = partner.metadata.get("thesis_quote") or (firm_meta or {}).get("thesis_quote")

    thesis_line = f"Why you: your thesis — \"{thesis}\" — is directly relevant." if thesis else "Why you: your focus directly overlaps with our wedge."
    stage_geo = []
    if stages:
        stage_geo.append(f"stage: {', '.join(stages[:2])}")
    if geos:
        stage_geo.append(f"geography: {', '.join(geos[:2])}")
    sg_line = f"(Context: {', '.join(stage_geo)})" if stage_geo else ""

    ctas = [
        "If this resonates, could we find 20 minutes next week to swap context?",
        "Open to a brief 15–20 min intro next week to compare notes?",
        "Would a short call next week (15–20 min) be reasonable to see if there’s a fit?",
    ]
    cta = pick(ctas)

    # Slightly longer, personable but professional
    lines = [
        f"Subject: {subject}",
        "",
        f"Hi {first_name},",
        "",
        opening,
        oneliner,
        sg_line,
        thesis_line,
        (
            f"We can share why customers prefer us and how we differ; happy to send the deck ahead of time."
        ),
        "",
        cta,
        "",
        "Best,",
        "[Your Name]",
        "[Your Company]",
    ]
    # Remove empty lines that might result from missing sg_line
    out = "\n".join([ln for ln in lines if ln is not None])
    return out


def build_match_cards(
    partners: Sequence[KnowledgeEntry],
    firm_lookup: Dict[str, KnowledgeEntry],
    company_info: str,
) -> List[Dict[str, Any]]:
    cards: List[Dict[str, Any]] = []
    for partner in partners:
        firm_name = partner.metadata.get("firm_name")
        firm_entry = None
        if firm_name:
            firm_entry = firm_lookup.get(firm_name.lower())
        firm_meta = firm_entry.metadata if firm_entry else {}

        partner_meta = partner.metadata
        portfolio = portfolio_names(firm_meta)
        cards.append(
            {
                "id": slugify([firm_name or partner.name, partner_meta.get("partner_name") or partner.name]),
                "firmName": firm_name or partner.name,
                "partnerName": partner_meta.get("partner_name") or partner.name.split("@")[0].strip(),
                "matchScore": score_to_percent(partner.score),
                "evidenceChips": build_evidence(partner, firm_meta),
                "email": partner_meta.get("email_hint") or firm_meta.get("email_hint"),
                "linkedIn": partner_meta.get("linkedin_url"),
                "thesis": partner_meta.get("thesis_quote") or firm_meta.get("thesis_quote"),
                "portfolio": portfolio,
                "contactHint": partner_meta.get("contact_hint") or firm_meta.get("contact_hint"),
                "sourceUrl": partner_meta.get("source_url") or firm_meta.get("source_url"),
                "emailTemplate": build_email_template(partner, firm_meta, company_info),
            }
        )
    return cards
