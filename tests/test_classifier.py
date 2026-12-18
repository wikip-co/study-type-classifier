from __future__ import annotations

from study_type_classifier import (
    StudyDesign,
    StudyScope,
    classify_study_type,
    is_specific_study_type,
)


def test_pubmed_publication_types_take_priority() -> None:
    res = classify_study_type(
        title="Effects of Vitamin D on Bone Density",
        abstract="We evaluated vitamin D outcomes across multiple arms.",
        publication_types=["Journal Article", "Meta-Analysis", "Systematic Review"],
        mesh_terms=["Humans"],
    )
    assert res.design == StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS
    assert res.label == "Systematic Review and Meta-Analysis"
    assert res.scope == StudyScope.HUMAN
    assert res.is_specific is True
    assert res.confidence >= 0.85


def test_animal_study_calling_for_future_clinical_trials_stays_animal() -> None:
    res = classify_study_type(
        title="Quercetin Reduces Hepatic Steatosis in High-Fat-Diet Mice",
        abstract=(
            "Male C57BL/6 mice were treated with quercetin for 12 weeks and showed reduced liver triglycerides. "
            "Future randomized controlled trials and clinical trials are needed to confirm these findings in humans."
        ),
        mesh_terms=["Animals", "Mice, Inbred C57BL"],
    )
    assert res.design == StudyDesign.IN_VIVO_ANIMAL
    assert res.label == "Animal Study: In Vivo"
    assert res.scope == StudyScope.ANIMAL


def test_in_vitro_study_with_references_citing_meta_analysis_stays_in_vitro() -> None:
    res = classify_study_type(
        title="Curcumin Induces Apoptosis in HepG2 Cells",
        abstract="HepG2 cells were exposed to curcumin in vitro for 48 hours.",
        body_text=(
            "## Methods\nCultured HepG2 cell line was maintained in DMEM.\n\n"
            "## References\n1. Smith et al. Curcumin: a systematic review and meta-analysis of randomized controlled trials."
        ),
        mesh_terms=["Cell Line, Tumor"],
    )
    assert res.design == StudyDesign.IN_VITRO_CELL
    assert res.label == "Cell Study: In Vitro"
    assert res.scope == StudyScope.CELL


def test_irb_and_peer_review_do_not_trigger_review_label() -> None:
    res = classify_study_type(
        title="Blood Pressure Changes Following Beetroot Juice Intake",
        abstract=(
            "This study was approved by the Institutional Review Board and underwent peer review. "
            "Forty healthy adults consumed beetroot juice daily."
        ),
        mesh_terms=["Humans"],
    )
    assert res.design == StudyDesign.RESEARCH_ARTICLE
    assert res.is_specific is False
    assert res.scope == StudyScope.HUMAN


def test_study_protocol_supersedes_described_rct() -> None:
    res = classify_study_type(
        title="Omega-3 Supplementation for Depression: A Study Protocol for a Randomized Controlled Trial",
        abstract="This paper describes the study protocol for a double-blind randomized controlled trial in 200 adults.",
    )
    assert res.design == StudyDesign.STUDY_PROTOCOL
    assert res.label == "Study Protocol"


def test_specific_review_subtype_refines_generic_pubmed_review() -> None:
    res = classify_study_type(
        title="Magnesium and Sleep Quality: A Scoping Review",
        abstract="We conducted a scoping review of human and animal evidence on magnesium and sleep.",
        publication_types=["Review"],
        mesh_terms=["Humans", "Animals"],
    )
    assert res.design == StudyDesign.SCOPING_REVIEW
    assert res.label == "Scoping Review"
    assert res.scope == StudyScope.MIXED


def test_specific_observational_subtype_refines_generic_observational() -> None:
    res = classify_study_type(
        title="Green Tea Intake and Stroke Risk: A Prospective Cohort Study",
        abstract="We followed 45,000 adults over 10 years in a prospective cohort study.",
        publication_types=["Observational Study"],
        mesh_terms=["Humans"],
    )
    assert res.design == StudyDesign.COHORT_STUDY
    assert res.label == "Human Study: Cohort Study"
    assert res.scope == StudyScope.HUMAN


def test_mesh_as_topic_is_ignored_for_scope() -> None:
    res = classify_study_type(
        title="Network Pharmacology and Molecular Docking of Resveratrol Targets",
        abstract="An in silico network pharmacology analysis identified key binding targets.",
        mesh_terms=["Molecular Docking Simulation", "Randomized Controlled Trials as Topic"],
    )
    assert res.design == StudyDesign.COMPUTATIONAL
    assert res.scope == StudyScope.COMPUTATIONAL


def test_is_specific_study_type_helper() -> None:
    assert is_specific_study_type("Systematic Review and Meta-Analysis") is True
    assert is_specific_study_type("Research Article") is False
    assert is_specific_study_type("Article") is False
    assert is_specific_study_type("") is False
    assert is_specific_study_type(None) is False


def test_explicit_cell_experiment_despite_secondary_docking():
    title = "Changes in MCF7 human breast cancer cells"
    supplementary = " In silico analysis was conducted."
    study = "MCF7 breast cancer cells were treated with the combination."
    result = classify_study_type(title=title, abstract=study + supplementary)
    assert result.scope == StudyScope.CELL
    assert result.design == StudyDesign.IN_VITRO_CELL
    assert any("treated with" in match.matched_text for match in result.evidence)
    for description in ("", "MCF7 human breast cancer cells were not treated.",
                        "Other cell lines were treated with the combination."):
        result = classify_study_type(title=title, abstract=description + supplementary)
        assert result.scope == StudyScope.COMPUTATIONAL
