"""Field-weighted, context-aware biomedical and scientific study-type classifier."""

from __future__ import annotations

import re
from collections.abc import Sequence

from .models import (
    DESIGN_LABELS,
    ClassificationResult,
    EvidenceMatch,
    StudyDesign,
    StudyScope,
)

# Field authority weights
WEIGHT_PUB_TYPE = 10.0
WEIGHT_TITLE = 6.0
WEIGHT_ABSTRACT = 3.5
WEIGHT_MESH = 3.0
WEIGHT_BODY = 1.2

# Sentences describing prior literature or future work should not dictate THIS paper's design
_FUTURE_OR_PRIOR_CONTEXT_RE = re.compile(
    r"\b(?:"
    r"future\s+(?:studies|research|trials?|clinical\s+trials?|randomized\s+controlled\s+trials?|rcts?)"
    r"|further\s+(?:studies|research|investigation|trials?|clinical\s+trials?|randomized\s+controlled\s+trials?|rcts?)"
    r"|warrant(?:s|ed)?\s+(?:further\s+|future\s+)?(?:clinical\s+trials?|studies|rcts?)"
    r"|needed\s+to\s+confirm"
    r"|previous(?:ly)?\s+(?:published\s+)?(?:meta[\-\s]?analyses|systematic\s+reviews?|studies|trials?|rcts?)"
    r"|prior\s+(?:meta[\-\s]?analyses|systematic\s+reviews?|studies|trials?|rcts?)"
    r"|earlier\s+(?:meta[\-\s]?analyses|systematic\s+reviews?|studies|trials?)"
    r"|recent\s+(?:meta[\-\s]?analyses|systematic\s+reviews?)\s+(?:have\s+)?(?:shown|reported|suggested|found)"
    r"|in\s+contrast\s+to\s+previous"
    r"|consistent\s+with\s+previous"
    r"|[A-Z][A-Za-z\-]+\s+et\s+al\.\s*(?:\(\d{4}[a-z]?\)\s*)?(?:performed|conducted|reported|showed|demonstrated|found|observed|evaluated|investigated|described|published|completed|carried\s+out|assessed|examined|reviewed)"
    r")\b",
    re.IGNORECASE,
)

# Non-design uses of "review" (e.g. Institutional Review Board, peer review)
_FALSE_REVIEW_RE = re.compile(
    r"\b(?:institutional\s+review\s+board|ethics\s+review|peer[\-\s]review(?:ed)?|"
    r"chart\s+review|medical\s+record\s+review|review\s+board|review\s+committee)\b",
    re.IGNORECASE,
)

# Split body before references / bibliography / discussion so cited studies are never matched
_BODY_CUTOFF_RE = re.compile(
    r"(?:^|\n)\s*(?:#{1,6}\s*)?(?:references|bibliography|discussion|acknowledgements?|funding|conflicts?\s+of\s+interest)\b",
    re.IGNORECASE,
)
_INLINE_REF_CUTOFF_RE = re.compile(
    r"(?:"
    r"#{1,6}\s+(?:references|bibliography)\b"
    r"|(?:[.?!]\s+)(?:References|REFERENCES|Bibliography|BIBLIOGRAPHY)\b"
    r"|\b(?:References|REFERENCES|Bibliography|BIBLIOGRAPHY)\s+(?:\[?1\]?[.)]?\s+[A-Z])"
    r")"
)
_METHODS_HEADING_RE = re.compile(
    r"(?:^|\n)\s*(?:#{1,6}\s*)?(?:materials?\s+and\s+methods?|methods?|study\s+design|experimental\s+design)\b",
    re.IGNORECASE,
)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_ABBREV_END_RE = re.compile(
    r"(?:\b(?:et\s+al|e\.g|i\.e|vs|dr|mr|mrs|ms|prof|fig|figs|no|vol|approx|cf|etc|st))\.$",
    re.IGNORECASE,
)

_RCT_MODIFIER = (
    r"(?:"
    r"(?:double|single|triple|quadruple|assessor|investigator|observer|participant)[\-\s]?(?:blind(?:ed)?|masked)"
    r"|open[\-\s]?label|unblinded|blinded"
    r"|(?:placebo|active|sham|vehicle|waitlist|usual[\-\s]?care)[\-\s]?controlled"
    r"|crossover|cross[\-\s]?over|parallel(?:[\-\s]?(?:group|arm))?"
    r"|multi[\-\s]?cent(?:er|re)|single[\-\s]?cent(?:er|re)"
    r"|cluster|factorial|pragmatic|adaptive|pilot|feasibility|prospective"
    r"|phase\s+(?:i{1,3}v?|[1-4][ab]?)"
    r"|(?:two|three|four|\d+)[\-\s]?arm"
    r"|dose[\-\s]?(?:ranging|finding|escalation)"
    r"|controlled|clinical|intervention(?:al)?|comparative|and"
    r")"
)

# Ordered regex rules per design
DESIGN_PATTERNS: dict[StudyDesign, tuple[re.Pattern[str], ...]] = {
    StudyDesign.STUDY_PROTOCOL: (
        re.compile(r"\bstudy\s+protocol\b", re.IGNORECASE),
        re.compile(r"\bprotocol\s+for\s+(?:a|an)\s+(?:randomized|randomised|clinical|systematic|scoping|cohort)", re.IGNORECASE),
        re.compile(r":\s*a\s+study\s+protocol\b", re.IGNORECASE),
    ),
    StudyDesign.UMBRELLA_REVIEW: (
        re.compile(r"\bumbrella\s+review\b", re.IGNORECASE),
        re.compile(r"\boverview\s+of\s+systematic\s+reviews\b", re.IGNORECASE),
        re.compile(r"\bmeta[\-\s]?review\b", re.IGNORECASE),
    ),
    StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS: (
        re.compile(r"\bsystematic\s+review\s+(?:and|&)\s+(?:network\s+|dose[\-\s]?response\s+)?meta[\-\s]?analysis\b", re.IGNORECASE),
        re.compile(r"\bmeta[\-\s]?analysis\s+(?:and|&)\s+systematic\s+review\b", re.IGNORECASE),
        re.compile(r"\bsystematic\s+review\b.{0,80}\bmeta[\-\s]?analysis\b", re.IGNORECASE),
    ),
    StudyDesign.META_ANALYSIS: (
        re.compile(r"\b(?:network\s+|dose[\-\s]?response\s+|bayesian\s+)?meta[\-\s]?analysis\b", re.IGNORECASE),
    ),
    StudyDesign.SYSTEMATIC_REVIEW: (
        re.compile(r"\bsystematic\s+(?:literature\s+)?review\b", re.IGNORECASE),
    ),
    StudyDesign.SCOPING_REVIEW: (
        re.compile(r"\bscoping\s+review\b", re.IGNORECASE),
    ),
    StudyDesign.NARRATIVE_REVIEW: (
        re.compile(r"\bnarrative\s+review\b", re.IGNORECASE),
        re.compile(r"\bstate[\-\s]of[\-\s]the[\-\s]art\s+review\b", re.IGNORECASE),
        re.compile(r"\bmini[\-\s]?review\b", re.IGNORECASE),
    ),
    StudyDesign.RANDOMIZED_CONTROLLED_TRIAL: (
        re.compile(
            rf"(?<!non-)(?<!non\s)(?<!quasi-)(?<!quasi\s)\brandomi[sz]ed(?:[\s,]+{_RCT_MODIFIER}){{0,6}}[\s,]+trial\b",
            re.IGNORECASE,
        ),
        re.compile(r"(?<!non-)(?<!non\s)\brandomi[sz]ed\s+controlled\s+trial\b", re.IGNORECASE),
        re.compile(r"\bdouble[\-\s]?blind(?:ed)?[\s,]+placebo[\-\s]?controlled\s+(?:trial|study)\b", re.IGNORECASE),
        re.compile(r"\b(?:an?|this)\s+rct\b", re.IGNORECASE),
    ),
    StudyDesign.CLINICAL_TRIAL: (
        re.compile(r"\b(?:phase\s+(?:i|ii|iii|iv|1|2|3|4)\s+)?clinical\s+trial\b", re.IGNORECASE),
        re.compile(r"\bnon[\-\s]?randomi[sz]ed\s+(?:controlled\s+)?trial\b", re.IGNORECASE),
        re.compile(r"\bopen[\-\s]?label\s+(?:clinical\s+|pilot\s+)?(?:trial|study)\b", re.IGNORECASE),
        re.compile(r"\bpilot\s+(?:clinical\s+)?(?:trial|intervention\s+study)\b", re.IGNORECASE),
    ),
    StudyDesign.COHORT_STUDY: (
        re.compile(r"\b(?:prospective|retrospective|longitudinal|birth|population[\-\s]?based)?\s*cohort\s+study\b", re.IGNORECASE),
        re.compile(r"\bprospective\s+(?:longitudinal\s+)?(?:observational\s+)?study\b", re.IGNORECASE),
    ),
    StudyDesign.CASE_CONTROL: (
        re.compile(r"\b(?:nested\s+|matched\s+|population[\-\s]?based\s+)?case[\-\s]?control\s+study\b", re.IGNORECASE),
        re.compile(r"\bcase[\-\s]?control\b", re.IGNORECASE),
    ),
    StudyDesign.CROSS_SECTIONAL: (
        re.compile(r"\bcross[\-\s]?sectional\s+(?:study|analysis|survey)\b", re.IGNORECASE),
        re.compile(r"\bcross[\-\s]?sectional\b", re.IGNORECASE),
    ),
    StudyDesign.OBSERVATIONAL: (
        re.compile(r"\bobservational\s+(?:study|cohort|analysis)\b", re.IGNORECASE),
        re.compile(r"\bretrospective\s+(?:study|analysis)\b", re.IGNORECASE),
    ),
    StudyDesign.CASE_REPORT: (
        re.compile(r"\bcase\s+report\b", re.IGNORECASE),
        re.compile(r"\bcase\s+series\b", re.IGNORECASE),
    ),
    StudyDesign.IN_VIVO_ANIMAL: (
        re.compile(r"\b(?:mouse|mice|murine|rat|rats|rodent|zebrafish|rabbit|porcine|canine|animal)\s+model(?:s)?\b", re.IGNORECASE),
        re.compile(r"\bin\s+(?:[\w\-/]+\s+){0,3}(?:mice|rats|rodents|zebrafish|rabbits|hamsters|pigs)\b", re.IGNORECASE),
        re.compile(r"\b(?:mice|rats|rodents|zebrafish|rabbits|hamsters|pigs)\s+(?:were\s+)?(?:treated|fed|administered|received|given|assigned|divided|injected|exposed|underwent)\b", re.IGNORECASE),
        re.compile(r"\banimal\s+(?:study|experiment|model)\b", re.IGNORECASE),
        re.compile(r"\bin\s+vivo\b", re.IGNORECASE),
    ),
    StudyDesign.IN_VITRO_CELL: (
        re.compile(r"\bin\s+vitro\b", re.IGNORECASE),
        re.compile(r"\b(?:cultured|primary|human|cancer|tumor)\s+cell\s+line(?:s)?\b", re.IGNORECASE),
        re.compile(r"\bcell\s+(?:line|culture|cultures)\b", re.IGNORECASE),
        re.compile(r"\b(?:hepg2|hela|mcf[\-\s]?7|raw\s*264\.7|caco[\-\s]?2|sh[\-\s]?sy5y|hek293|ht[\-\s]?29|a549)\s+cells?\b", re.IGNORECASE),
    ),
    StudyDesign.COMPUTATIONAL: (
        re.compile(r"\bin\s+silico\b", re.IGNORECASE),
        re.compile(r"\bmolecular\s+docking\b", re.IGNORECASE),
        re.compile(r"\bnetwork\s+pharmacology\b", re.IGNORECASE),
        re.compile(r"\bmolecular\s+dynamics\s+simulation\b", re.IGNORECASE),
        re.compile(r"\bcomputational\s+(?:study|analysis|modeling|modelling)\b", re.IGNORECASE),
    ),
    StudyDesign.REVIEW: (
        re.compile(r":\s*(?:a|an)\s+(?:comprehensive\s+|updated\s+|critical\s+|current\s+)?review\b", re.IGNORECASE),
        re.compile(r"\b(?:comprehensive|critical|literature|updated|current)\s+review\b", re.IGNORECASE),
        re.compile(r"\bthis\s+review\s+(?:summarizes|examines|discusses|explores|evaluates|focuses|provides)\b", re.IGNORECASE),
    ),
}

# Scope detection patterns (for determining StudyScope)
_AMBIGUOUS_HUMAN_SCOPE_RE = re.compile(r"\b(?:adults?|subjects?)\b", re.IGNORECASE)

SCOPE_PATTERNS: dict[StudyScope, tuple[re.Pattern[str], ...]] = {
    StudyScope.HUMAN: (
        re.compile(r"\b(?:patients?|participants?|volunteers?|children|infants?|pregnant\s+women|elderly|men\s+and\s+women|humans|human\s+studies|human\s+subjects?)\b", re.IGNORECASE),
        re.compile(r"\bclinical\s+trials?\b|\brandomi[sz]ed\s+controlled\s+trials?\b|\bcohort\s+study\b|\bcase[\-\s]?control\b|\bcase\s+report\b", re.IGNORECASE),
    ),
    StudyScope.ANIMAL: (
        re.compile(r"\b(?:mice|mouse|murine|rats?|rodents?|wistar|sprague[\-\s]?dawley|c57bl/6|balb/c|zebrafish|rabbits?|hamsters?|porcine|in animals|animal\s+models?|animal\s+studies)\b", re.IGNORECASE),
    ),
    StudyScope.CELL: (
        re.compile(r"\b(?:in\s+vitro|cell\s+line(?:s)?|cell\s+culture(?:s)?|cultured\s+cells?|hepg2|hela|mcf[\-\s]?7|raw\s*264\.7|caco[\-\s]?2|sh[\-\s]?sy5y|hek293)\b", re.IGNORECASE),
    ),
    StudyScope.COMPUTATIONAL: (
        re.compile(r"\b(?:in\s+silico|molecular\s+docking|network\s+pharmacology|molecular\s+dynamics)\b", re.IGNORECASE),
    ),
}

# Priority tie-breaking order when scores are equal (more specific wins)
DESIGN_PRIORITY: dict[StudyDesign, int] = {
    StudyDesign.STUDY_PROTOCOL: 100,
    StudyDesign.UMBRELLA_REVIEW: 95,
    StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS: 90,
    StudyDesign.META_ANALYSIS: 85,
    StudyDesign.SYSTEMATIC_REVIEW: 80,
    StudyDesign.SCOPING_REVIEW: 75,
    StudyDesign.NARRATIVE_REVIEW: 70,
    StudyDesign.RANDOMIZED_CONTROLLED_TRIAL: 65,
    StudyDesign.CLINICAL_TRIAL: 60,
    StudyDesign.COHORT_STUDY: 55,
    StudyDesign.CASE_CONTROL: 50,
    StudyDesign.CROSS_SECTIONAL: 45,
    StudyDesign.OBSERVATIONAL: 40,
    StudyDesign.CASE_REPORT: 35,
    StudyDesign.IN_VIVO_ANIMAL: 30,
    StudyDesign.IN_VITRO_CELL: 25,
    StudyDesign.COMPUTATIONAL: 20,
    StudyDesign.REVIEW: 15,
    StudyDesign.RESEARCH_ARTICLE: 0,
}

HUMAN_CLINICAL_DESIGNS = frozenset(
    {
        StudyDesign.RANDOMIZED_CONTROLLED_TRIAL,
        StudyDesign.CLINICAL_TRIAL,
        StudyDesign.COHORT_STUDY,
        StudyDesign.CASE_CONTROL,
        StudyDesign.CROSS_SECTIONAL,
        StudyDesign.OBSERVATIONAL,
        StudyDesign.CASE_REPORT,
    }
)

REVIEW_DESIGNS = frozenset(
    {
        StudyDesign.UMBRELLA_REVIEW,
        StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS,
        StudyDesign.META_ANALYSIS,
        StudyDesign.SYSTEMATIC_REVIEW,
        StudyDesign.SCOPING_REVIEW,
        StudyDesign.NARRATIVE_REVIEW,
        StudyDesign.REVIEW,
    }
)


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences while protecting common scholarly abbreviations."""
    sentences: list[str] = []
    start = 0
    for match in _SENTENCE_SPLIT_RE.finditer(text):
        if "\n" not in match.group(0) and _ABBREV_END_RE.search(text[start : match.start()]):
            continue
        chunk = text[start : match.start()].strip()
        if chunk:
            sentences.append(chunk)
        start = match.end()
    tail = text[start:].strip()
    if tail:
        sentences.append(tail)
    return sentences


def _filter_non_target_sentences(text: str) -> str:
    """Remove sentences that clearly discuss prior or future studies rather than this paper."""
    if not text:
        return ""
    cleaned_sentences: list[str] = []
    for stripped in _split_sentences(text):
        if _FUTURE_OR_PRIOR_CONTEXT_RE.search(stripped):
            continue
        cleaned_sentences.append(_FALSE_REVIEW_RE.sub(" ", stripped))
    return " ".join(cleaned_sentences)


def _extract_body_signal_window(body_text: str, *, max_chars: int = 3000) -> str:
    """Extract only safe non-reference body text (preferring Methods section when present)."""
    if not body_text or not body_text.strip():
        return ""
    cutoffs = [m.start() for m in (_BODY_CUTOFF_RE.search(body_text), _INLINE_REF_CUTOFF_RE.search(body_text)) if m]
    safe_body = body_text[: min(cutoffs)] if cutoffs else body_text
    # Flattened PMC pages can spend the entire signal budget on affiliations.
    # Require the article header, so a cited abstract cannot move the cutoff.
    start = re.search(r"\bPMCID:\s*PMC\d+\s+PMID:\s*\d+\s+Abstract\b", safe_body[:16000], re.I)
    if start:
        safe_body = safe_body[start.end():]
    methods_match = _METHODS_HEADING_RE.search(safe_body)
    if methods_match:
        window = safe_body[methods_match.start() : methods_match.start() + max_chars]
    else:
        window = safe_body[:max_chars]
    return _filter_non_target_sentences(window)


def _score_publication_types(
    publication_types: Sequence[str],
    scores: dict[StudyDesign, float],
    evidence: list[EvidenceMatch],
) -> None:
    normalized = {pt.strip().lower() for pt in publication_types if pt and pt.strip()}
    if not normalized:
        return

    def _add(design: StudyDesign, matched: str, weight: float = WEIGHT_PUB_TYPE) -> None:
        scores[design] = scores.get(design, 0.0) + weight
        evidence.append(EvidenceMatch("publication_types", str(design), matched, weight))

    if "meta-analysis" in normalized and "systematic review" in normalized:
        _add(StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS, "Meta-Analysis + Systematic Review", WEIGHT_PUB_TYPE + 2.0)
    elif "meta-analysis" in normalized:
        _add(StudyDesign.META_ANALYSIS, "Meta-Analysis", WEIGHT_PUB_TYPE + 1.0)
    elif "systematic review" in normalized:
        _add(StudyDesign.SYSTEMATIC_REVIEW, "Systematic Review", WEIGHT_PUB_TYPE + 1.0)

    if "randomized controlled trial" in normalized:
        _add(StudyDesign.RANDOMIZED_CONTROLLED_TRIAL, "Randomized Controlled Trial", WEIGHT_PUB_TYPE + 1.0)
    elif "controlled clinical trial" in normalized or "clinical trial" in normalized or any(
        pt.startswith("clinical trial, phase") for pt in normalized
    ):
        _add(StudyDesign.CLINICAL_TRIAL, "Clinical Trial", WEIGHT_PUB_TYPE)

    if "observational study" in normalized:
        _add(StudyDesign.OBSERVATIONAL, "Observational Study", WEIGHT_PUB_TYPE - 1.0)

    if "case reports" in normalized or "case report" in normalized:
        _add(StudyDesign.CASE_REPORT, "Case Reports", WEIGHT_PUB_TYPE)

    if "review" in normalized and not (
        "meta-analysis" in normalized or "systematic review" in normalized
    ):
        # Give PubMed "Review" a strong baseline, while allowing more specific title review subtypes to refine it
        _add(StudyDesign.REVIEW, "Review", WEIGHT_PUB_TYPE - 2.0)


def _score_text_field(
    field_name: str,
    text: str,
    weight: float,
    scores: dict[StudyDesign, float],
    evidence: list[EvidenceMatch],
) -> None:
    if not text:
        return
    for design, patterns in DESIGN_PATTERNS.items():
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                # Title-only "review" check is stricter in abstract/body
                if design == StudyDesign.REVIEW and field_name == "body":
                    continue
                scores[design] = scores.get(design, 0.0) + weight
                evidence.append(
                    EvidenceMatch(
                        field=field_name,
                        signal=str(design),
                        matched_text=match.group(0),
                        weight=weight,
                    )
                )
                break


def _detect_scope(
    *,
    title: str,
    abstract_clean: str,
    mesh_terms: Sequence[str],
    body_clean: str,
    chosen_design: StudyDesign,
) -> tuple[StudyScope, list[EvidenceMatch]]:
    scope_scores: dict[StudyScope, float] = {}
    scope_evidence: list[EvidenceMatch] = []

    # 1. MeSH terms (excluding "... as Topic" descriptors)
    for term in mesh_terms:
        cleaned = (term or "").strip()
        lowered = cleaned.lower()
        if not lowered or "as topic" in lowered:
            continue
        if lowered == "humans":
            scope_scores[StudyScope.HUMAN] = scope_scores.get(StudyScope.HUMAN, 0.0) + WEIGHT_MESH
            scope_evidence.append(EvidenceMatch("mesh_terms", "scope:human", cleaned, WEIGHT_MESH))
        elif lowered in {"animals", "mice", "rats", "rodentia", "zebrafish", "rabbits"} or lowered.startswith(("mice,", "rats,")):
            scope_scores[StudyScope.ANIMAL] = scope_scores.get(StudyScope.ANIMAL, 0.0) + WEIGHT_MESH
            scope_evidence.append(EvidenceMatch("mesh_terms", "scope:animal", cleaned, WEIGHT_MESH))
        elif lowered in {"cells, cultured", "cell line", "cell line, tumor"} or "cell line" in lowered:
            scope_scores[StudyScope.CELL] = scope_scores.get(StudyScope.CELL, 0.0) + WEIGHT_MESH
            scope_evidence.append(EvidenceMatch("mesh_terms", "scope:cell", cleaned, WEIGHT_MESH))
        elif "molecular docking" in lowered or "computer simulation" in lowered:
            scope_scores[StudyScope.COMPUTATIONAL] = scope_scores.get(StudyScope.COMPUTATIONAL, 0.0) + WEIGHT_MESH
            scope_evidence.append(EvidenceMatch("mesh_terms", "scope:computational", cleaned, WEIGHT_MESH))

    # 2. Title, abstract, body scope patterns
    for field_name, text, weight in (
        ("title", title, 4.0),
        ("abstract", abstract_clean, 2.5),
        ("body", body_clean, 1.0),
    ):
        if not text:
            continue
        # Exclusion criteria describe populations the review did not study.
        if chosen_design in REVIEW_DESIGNS:
            text = re.sub(r"\bexcluded\s+(?:(?:non-human|human|animal|in vitro|disease-focused|topical|and|or)[, ]+){1,9}studies\b", " ", text, flags=re.I)
            text = re.sub(r"\b(?:in vitro|animal|human) studies were excluded\b", " ", text, flags=re.I)
        for scope, patterns in SCOPE_PATTERNS.items():
            matched_obj: re.Match[str] | None = None
            for pattern in patterns:
                match = pattern.search(text)
                if match:
                    matched_obj = match
                    break
            if matched_obj is None and scope == StudyScope.HUMAN:
                # Only treat "adult(s)" / "subject(s)" as human-scope cues in sentences
                # that do not contain animal species cues (e.g. "Adult Male Wistar Rats").
                animal_patterns = SCOPE_PATTERNS[StudyScope.ANIMAL]
                for sentence in _split_sentences(text):
                    if any(ap.search(sentence) for ap in animal_patterns):
                        continue
                    ambig = _AMBIGUOUS_HUMAN_SCOPE_RE.search(sentence)
                    if ambig:
                        matched_obj = ambig
                        break
            if matched_obj is not None:
                scope_scores[scope] = scope_scores.get(scope, 0.0) + weight
                scope_evidence.append(
                    EvidenceMatch(field_name, f"scope:{scope}", matched_obj.group(0), weight)
                )

    # Reviews can include cell experiments alongside clinical or in vivo work.
    if chosen_design in REVIEW_DESIGNS and re.search(
        r"\b(?:clinical,?\s+)?in (vitro|vivo),?\s+(?:and\s+)?in (?!\1)(?:vivo|vitro)\b",
        title + " " + abstract_clean, re.I
    ):
        return StudyScope.MIXED, scope_evidence

    # Explicitly combined preclinical methods in the title outrank a single
    # winning design. In vivo alone does not establish the species.
    if (chosen_design in {StudyDesign.IN_VIVO_ANIMAL, StudyDesign.IN_VITRO_CELL, StudyDesign.COMPUTATIONAL}
            and len(set(re.findall(r"\bin (vitro|vivo|silico)\b", title.lower()))) >= 2):
        return StudyScope.MIXED, scope_evidence

    # Primary designs imply scope directly when not mixed
    if chosen_design in HUMAN_CLINICAL_DESIGNS:
        if scope_scores.get(StudyScope.ANIMAL, 0.0) >= 4.0 and scope_scores.get(StudyScope.HUMAN, 0.0) < 4.0:
            return StudyScope.ANIMAL, scope_evidence
        return StudyScope.HUMAN, scope_evidence
    if chosen_design == StudyDesign.IN_VIVO_ANIMAL:
        if scope_scores.get(StudyScope.CELL, 0.0) >= 4.0 and scope_scores.get(StudyScope.HUMAN, 0.0) >= 4.0:
            return StudyScope.MIXED, scope_evidence
        return StudyScope.ANIMAL, scope_evidence
    if chosen_design == StudyDesign.IN_VITRO_CELL:
        return StudyScope.CELL, scope_evidence
    if chosen_design == StudyDesign.COMPUTATIONAL:
        return StudyScope.COMPUTATIONAL, scope_evidence

    if not scope_scores:
        return StudyScope.UNKNOWN, scope_evidence

    # For reviews / generic research articles, detect mixed evidence when multiple scopes are strongly present
    strong_scopes = [s for s, val in scope_scores.items() if val >= 2.5]
    if len(strong_scopes) >= 2 and (
        (
            StudyScope.HUMAN in strong_scopes
            and (StudyScope.ANIMAL in strong_scopes or StudyScope.CELL in strong_scopes)
        )
        or (StudyScope.ANIMAL in strong_scopes and StudyScope.CELL in strong_scopes)
    ):
        return StudyScope.MIXED, scope_evidence

    best_scope = max(scope_scores.items(), key=lambda kv: kv[1])[0]
    return best_scope, scope_evidence


# @lat: [[lat.md/operation#Distinguish design from scope]]
def classify_study_type(
    *,
    title: str = "",
    abstract: str = "",
    publication_types: Sequence[str] = (),
    mesh_terms: Sequence[str] = (),
    body_text: str = "",
) -> ClassificationResult:
    """Classify the scientific study type and population/model scope with field-weighted evidence."""
    clean_title = _FALSE_REVIEW_RE.sub(" ", (title or "").strip())
    clean_abstract = _filter_non_target_sentences(abstract or "")
    clean_body = _extract_body_signal_window(body_text or "")

    scores: dict[StudyDesign, float] = {}
    evidence: list[EvidenceMatch] = []

    _score_publication_types(publication_types, scores, evidence)
    _score_text_field("title", clean_title, WEIGHT_TITLE, scores, evidence)
    _score_text_field("abstract", clean_abstract, WEIGHT_ABSTRACT, scores, evidence)
    _score_text_field("body", clean_body, WEIGHT_BODY, scores, evidence)

    # Combine systematic_review + meta_analysis when both appear across title/abstract
    if (
        scores.get(StudyDesign.SYSTEMATIC_REVIEW, 0.0) >= WEIGHT_ABSTRACT
        and scores.get(StudyDesign.META_ANALYSIS, 0.0) >= WEIGHT_ABSTRACT
    ):
        combined_score = max(
            scores.get(StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS, 0.0),
            scores[StudyDesign.SYSTEMATIC_REVIEW] + scores[StudyDesign.META_ANALYSIS],
        )
        scores[StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS] = combined_score

    # Allow specific review subtypes in title/abstract to supersede generic PubMed "Review"
    generic_review_score = scores.get(StudyDesign.REVIEW, 0.0)
    if generic_review_score > 0:
        for specific_review in (
            StudyDesign.UMBRELLA_REVIEW,
            StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS,
            StudyDesign.META_ANALYSIS,
            StudyDesign.SYSTEMATIC_REVIEW,
            StudyDesign.SCOPING_REVIEW,
            StudyDesign.NARRATIVE_REVIEW,
        ):
            if scores.get(specific_review, 0.0) >= WEIGHT_ABSTRACT:
                scores[specific_review] = scores[specific_review] + generic_review_score

    # Allow specific observational subtypes (cohort, case-control, cross-sectional) to refine generic "Observational Study"
    generic_obs_score = scores.get(StudyDesign.OBSERVATIONAL, 0.0)
    if generic_obs_score > 0:
        for specific_obs in (
            StudyDesign.COHORT_STUDY,
            StudyDesign.CASE_CONTROL,
            StudyDesign.CROSS_SECTIONAL,
        ):
            if scores.get(specific_obs, 0.0) >= WEIGHT_ABSTRACT:
                scores[specific_obs] = scores[specific_obs] + generic_obs_score

    # If a paper is explicitly a study protocol in title/abstract, boost protocol over the trial it describes
    is_protocol = scores.get(StudyDesign.STUDY_PROTOCOL, 0.0) >= WEIGHT_ABSTRACT
    if is_protocol:
        scores[StudyDesign.STUDY_PROTOCOL] += 10.0

    # Explicit review signals in the title (e.g. "Berberine in Adult Male Wistar Rats: A Systematic Review")
    # take precedence over primary animal/cell species cues unless the paper is a study protocol.
    title_review_designs = {
        StudyDesign(ev.signal)
        for ev in evidence
        if ev.field == "title" and ev.signal in REVIEW_DESIGNS
    }
    review_in_title = bool(title_review_designs)
    if review_in_title and not is_protocol:
        for rev_design in title_review_designs:
            scores[rev_design] = scores.get(rev_design, 0.0) + WEIGHT_TITLE
        if (
            StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS in scores
            and StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS not in title_review_designs
            and (
                StudyDesign.SYSTEMATIC_REVIEW in title_review_designs
                or StudyDesign.META_ANALYSIS in title_review_designs
            )
        ):
            scores[StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS] += WEIGHT_TITLE

    # If title explicitly names an animal/cell model and has no PubMed human clinical pub_type,
    # prevent stray abstract mentions of "clinical trial" from overriding preclinical design.
    has_human_pub_type = any(
        ev.field == "publication_types" and ev.signal in {str(d) for d in HUMAN_CLINICAL_DESIGNS}
        for ev in evidence
    )
    if not has_human_pub_type and not review_in_title:
        title_is_animal = any(
            ev.field == "title" and ev.signal == str(StudyDesign.IN_VIVO_ANIMAL) for ev in evidence
        )
        title_is_cell = any(
            ev.field == "title" and ev.signal == str(StudyDesign.IN_VITRO_CELL) for ev in evidence
        )
        if title_is_animal:
            scores[StudyDesign.IN_VIVO_ANIMAL] = scores.get(StudyDesign.IN_VIVO_ANIMAL, 0.0) + 4.0
        if title_is_cell:
            scores[StudyDesign.IN_VITRO_CELL] = scores.get(StudyDesign.IN_VITRO_CELL, 0.0) + 4.0

    # If a study combines both in vivo animal and in vitro cell experiments (very common in pharmacology),
    # prefer in vivo animal over in vitro cell when both are present at similar strength.
    if (
        not review_in_title
        and scores.get(StudyDesign.IN_VIVO_ANIMAL, 0.0) >= WEIGHT_ABSTRACT
        and scores.get(StudyDesign.IN_VITRO_CELL, 0.0) >= WEIGHT_ABSTRACT
        and scores[StudyDesign.IN_VIVO_ANIMAL] >= scores[StudyDesign.IN_VITRO_CELL] - 2.5
    ):
        scores[StudyDesign.IN_VIVO_ANIMAL] += 3.0

    if not scores:
        chosen = StudyDesign.RESEARCH_ARTICLE
        confidence = 0.2
    else:
        chosen, top_score = max(
            scores.items(),
            key=lambda kv: (kv[1], DESIGN_PRIORITY.get(kv[0], 0)),
        )
        # Calibrate confidence into [0.35, 0.99] based on top score and margin
        sorted_scores = sorted(scores.values(), reverse=True)
        second_score = sorted_scores[1] if len(sorted_scores) > 1 else 0.0
        margin = max(0.0, top_score - second_score)
        raw_conf = 0.40 + min(0.45, top_score / 18.0) + min(0.14, margin / 15.0)
        confidence = round(min(0.99, max(0.35, raw_conf)), 3)

    # A docking component can accompany a primary cell experiment. Require a
    # title naming the cell line and actual treatment of that line in the abstract.
    if chosen == StudyDesign.COMPUTATIONAL:
        line = re.search(
            r"\b(hepg2|hela|mcf[- ]?7|caco[- ]?2|hek293|a549) "
            r"(?:(?:human|breast|liver|lung|colon|cancer|tumou?r|carcinoma) ){1,4}cells\b",
            clean_title, re.I,
        )
        if line and not re.search(r"\b(?:in silico|computational|molecular docking)\b", clean_title, re.I):
            treated = re.search(
                r"\b" + re.escape(line[1]) + r" (?:human )?"
                r"(?:(?:breast|liver|lung|colon|cancer|tumou?r|carcinoma) ){0,3}cells "
                r"were (?:treated with|exposed to|incubated with)\b",
                clean_abstract, re.I,
            )
            if treated:
                chosen = StudyDesign.IN_VITRO_CELL
                confidence = min(confidence, 0.80)
                evidence.append(EvidenceMatch("abstract", str(chosen), treated[0], WEIGHT_ABSTRACT))

    # A review can summarize trials in tables far beyond the methods window.
    # Only promote to mixed when both types are explicit before the bibliography.
    review_body = ""
    if chosen in REVIEW_DESIGNS:
        review_body = re.split(r"(?:#{1,5}\s+|[.?!]\s+|\n)(?:References|Bibliography)\b",
                               (body_text or "")[:100000], maxsplit=1, flags=re.I)[0]
        review_body = " ".join(
            sentence for sentence in re.split(r"[.?!\n]", review_body)
            if not re.search(r"\b(?:exclud(?:e[ds]?|ing)|exclusion|not included)\b", sentence, re.I)
        )
    scope, scope_evidence = _detect_scope(
        title=clean_title,
        abstract_clean=clean_abstract,
        mesh_terms=mesh_terms,
        body_clean=clean_body,
        chosen_design=chosen,
    )

    if scope in {StudyScope.UNKNOWN, StudyScope.CELL} and review_body:
        clinical = re.search(r"\b(?:randomi[sz]ed controlled clinical trials?|clinical trials? in human participants)\b",
                             review_body, re.I)
        lab = re.search(r"\b(?:in vitro|ex vivo)\b", review_body, re.I)
        if clinical and lab:
            scope = StudyScope.MIXED
            for match in (clinical, lab):
                scope_evidence.append(EvidenceMatch("body", "scope:mixed", match.group(), 1.0))

    # Guard: if chosen is a human clinical design from weak text only, yet MeSH/title says animal-only, reclassify
    if (
        chosen in HUMAN_CLINICAL_DESIGNS
        and not has_human_pub_type
        and scope == StudyScope.ANIMAL
    ):
        chosen = StudyDesign.IN_VIVO_ANIMAL
        confidence = round(max(0.55, confidence - 0.1), 3)

    all_evidence = [*evidence, *scope_evidence]
    label = DESIGN_LABELS[chosen]
    return ClassificationResult(
        label=label,
        design=chosen,
        scope=scope,
        confidence=confidence,
        is_specific=chosen != StudyDesign.RESEARCH_ARTICLE,
        evidence=all_evidence,
    )


def is_specific_study_type(label: str | None) -> bool:
    """Return True if a recorded study type label is specific rather than a generic fallback."""
    normalized = (label or "").strip().lower()
    return normalized not in {
        "",
        "article",
        "research article",
        "original article",
        "journal article",
        "unknown",
    }
