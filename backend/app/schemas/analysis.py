"""Normalized request and response schemas shared across all analyzers."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


AnalysisStatus = Literal["completed", "unavailable", "error"]
AnalysisType = Literal["message", "url", "payment_screenshot", "media"]
RiskLevel = Literal["low", "medium", "high", "unable_to_assess"]
ScoreType = Literal["heuristic", "model"]
IndicatorSeverity = Literal["info", "low", "medium", "high"]


class Indicator(BaseModel):
    """Single explainable signal detected during analysis."""

    code: str
    label: str
    description: str
    severity: IndicatorSeverity


class AnalysisResponse(BaseModel):
    """Unified analysis response contract across all checker endpoints."""

    status: AnalysisStatus
    analysis_type: AnalysisType
    risk_level: RiskLevel
    risk_score: Optional[int] = Field(default=None, ge=0, le=100)
    score_type: Optional[ScoreType] = None
    summary: str
    indicators: List[Indicator] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Consistent error envelope that never leaks stack traces or secrets."""

    status: Literal["error"] = "error"
    code: str
    message: str
    details: Optional[List[str]] = None


class MessageAnalyzeRequest(BaseModel):
    """Input payload for suspicious message analysis."""

    text: str = Field(..., description="Plain-text message content to inspect.")


class UrlAnalyzeRequest(BaseModel):
    """Input payload for URL structural analysis."""

    url: str = Field(..., description="HTTP or HTTPS URL to inspect structurally.")
