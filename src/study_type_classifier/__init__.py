from __future__ import annotations

from .classifier import classify_study_type, is_specific_study_type
from .cli import main
from .models import (
    DESIGN_LABELS,
    ClassificationResult,
    EvidenceMatch,
    StudyDesign,
    StudyScope,
)

__all__ = [
    "DESIGN_LABELS",
    "ClassificationResult",
    "EvidenceMatch",
    "StudyDesign",
    "StudyScope",
    "classify_study_type",
    "is_specific_study_type",
    "main",
]
