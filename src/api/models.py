from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class FilterPayload(BaseModel):
    stages: Optional[List[str]] = Field(default=None)
    geos: Optional[List[str]] = Field(default=None)
    keywords: Optional[List[str]] = Field(default=None)


class MatchCard(BaseModel):
    id: str
    firmName: str
    partnerName: str
    matchScore: int
    evidenceChips: List[str]
    email: Optional[str] = None
    linkedIn: Optional[str] = None
    thesis: Optional[str] = None
    portfolio: List[str] = Field(default_factory=list)
    contactHint: Optional[str] = None
    sourceUrl: Optional[str] = None
    emailTemplate: Optional[str] = None


class SourceRef(BaseModel):
    label: str
    url: str


class MatchResponse(BaseModel):
    matches: List[MatchCard]
    filtersApplied: FilterPayload
    emailsMarkdown: Optional[str] = None
    workflowSummary: Optional[str] = None
    sources: List[SourceRef] = Field(default_factory=list)


class ErrorDetails(BaseModel):
    code: str
    message: str
    details: Optional[dict] = None


class ErrorResponse(BaseModel):
    error: ErrorDetails
