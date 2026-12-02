from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class StudyDesign(StrEnum):
    UMBRELLA_REVIEW = "umbrella_review"
    SYSTEMATIC_REVIEW_META_ANALYSIS = "systematic_review_meta_analysis"
    META_ANALYSIS = "meta_analysis"
    SYSTEMATIC_REVIEW = "systematic_review"
    SCOPING_REVIEW = "scoping_review"
    NARRATIVE_REVIEW = "narrative_review"
    REVIEW = "review"
    RANDOMIZED_CONTROLLED_TRIAL = "randomized_controlled_trial"
    CLINICAL_TRIAL = "clinical_trial"
    COHORT_STUDY = "cohort_study"
    CASE_CONTROL = "case_control"
    CROSS_SECTIONAL = "cross_sectional"
    OBSERVATIONAL = "observational"
    CASE_REPORT = "case_report"
    STUDY_PROTOCOL = "study_protocol"
    IN_VIVO_ANIMAL = "in_vivo_animal"
    IN_VITRO_CELL = "in_vitro_cell"
    COMPUTATIONAL = "computational"
    RESEARCH_ARTICLE = "research_article"


class StudyScope(StrEnum):
    HUMAN = "human"
    ANIMAL = "animal"
    CELL = "cell"
    COMPUTATIONAL = "computational"
    MIXED = "mixed"
    UNKNOWN = "unknown"


DESIGN_LABELS: dict[StudyDesign, str] = {
    StudyDesign.UMBRELLA_REVIEW: "Umbrella Review",
    StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS: "Systematic Review and Meta-Analysis",
    StudyDesign.META_ANALYSIS: "Meta-Analysis",
    StudyDesign.SYSTEMATIC_REVIEW: "Systematic Review",
    StudyDesign.SCOPING_REVIEW: "Scoping Review",
    StudyDesign.NARRATIVE_REVIEW: "Narrative Review",
    StudyDesign.REVIEW: "Review",
    StudyDesign.RANDOMIZED_CONTROLLED_TRIAL: "Human Study: Randomized Controlled Trial",
    StudyDesign.CLINICAL_TRIAL: "Human Study: Clinical Trial",
    StudyDesign.COHORT_STUDY: "Human Study: Cohort Study",
    StudyDesign.CASE_CONTROL: "Human Study: Case-Control",
    StudyDesign.CROSS_SECTIONAL: "Human Study: Cross-Sectional",
    StudyDesign.OBSERVATIONAL: "Human Study: Observational",
    StudyDesign.CASE_REPORT: "Case Report",
    StudyDesign.STUDY_PROTOCOL: "Study Protocol",
    StudyDesign.IN_VIVO_ANIMAL: "Animal Study: In Vivo",
    StudyDesign.IN_VITRO_CELL: "Cell Study: In Vitro",
    StudyDesign.COMPUTATIONAL: "Computational Study",
    StudyDesign.RESEARCH_ARTICLE: "Research Article",
}


@dataclass(frozen=True, slots=True)
class EvidenceMatch:
    field: str
    signal: str
    matched_text: str
    weight: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ClassificationResult:
    label: str
    design: StudyDesign
    scope: StudyScope
    confidence: float
    is_specific: bool
    evidence: list[EvidenceMatch] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "design": str(self.design),
            "scope": str(self.scope),
            "confidence": self.confidence,
            "is_specific": self.is_specific,
            "evidence": [ev.to_dict() for ev in self.evidence],
        }
