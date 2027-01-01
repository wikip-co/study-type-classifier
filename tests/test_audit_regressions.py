"""Regression tests for AUD-008 and AUD-018 audit findings in study-type-classifier."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

from study_type_classifier import StudyDesign, StudyScope, classify_study_type
from study_type_classifier.cli import main


def test_animal_systematic_review_beats_in_vivo_and_keeps_animal_scope() -> None:
    res = classify_study_type(
        title="Effects of Berberine in Adult Male Wistar Rats: A Systematic Review",
        abstract="Studies in adult rats were reviewed.",
    )
    assert res.design == StudyDesign.SYSTEMATIC_REVIEW
    assert res.scope == StudyScope.ANIMAL

    res_ma = classify_study_type(
        title="Effects of Berberine in Adult Male Wistar Rats: A Systematic Review and Meta-Analysis",
        abstract="We pooled 14 studies in adult male Wistar rats treated with berberine.",
    )
    assert res_ma.design == StudyDesign.SYSTEMATIC_REVIEW_META_ANALYSIS
    assert res_ma.scope == StudyScope.ANIMAL


def test_multi_modifier_rct_classification() -> None:
    res = classify_study_type(
        title="Curcumin for Arthritis: A Randomized, Open-Label, Parallel-Group Trial",
        abstract="Participants with knee osteoarthritis were assigned to curcumin or standard care.",
    )
    assert res.design == StudyDesign.RANDOMIZED_CONTROLLED_TRIAL
    assert res.scope == StudyScope.HUMAN

    res2 = classify_study_type(
        title="Omega-3 Fatty Acids in Dry Eye: A Randomized, Multicenter, Active-Controlled, Phase III Trial",
        abstract="Patients were followed for 12 weeks.",
    )
    assert res2.design == StudyDesign.RANDOMIZED_CONTROLLED_TRIAL

    # Non-randomized trial must NOT be misclassified as RCT
    non_rct = classify_study_type(
        title="Curcumin for Arthritis: A Non-Randomized Controlled Trial",
        abstract="Patients received curcumin in a non-randomized trial.",
    )
    assert non_rct.design == StudyDesign.CLINICAL_TRIAL


def test_adult_and_subjects_suppressed_with_animal_species_cues() -> None:
    res = classify_study_type(
        title="Neuroprotective Effects of Curcumin in Adult Male Wistar Rats",
        abstract="Adult rat subjects received oral curcumin for 4 weeks.",
    )
    assert res.design == StudyDesign.IN_VIVO_ANIMAL
    assert res.scope == StudyScope.ANIMAL

    # Explicit human cue alongside adult rats should still be mixed in a review
    mixed_rev = classify_study_type(
        title="Berberine in Adult Male Wistar Rats and Human Patients: A Systematic Review",
        abstract="Evidence from adult rats and clinical patients was synthesized.",
    )
    assert mixed_rev.design == StudyDesign.SYSTEMATIC_REVIEW
    assert mixed_rev.scope == StudyScope.MIXED


def test_et_al_and_abbreviations_do_not_split_sentences() -> None:
    res = classify_study_type(
        title="Quercetin Modulates Hepatic Lipid Metabolism in Mice",
        abstract=(
            "Smith et al. performed a randomized controlled trial in adults. "
            "Previous studies (e.g. a double-blind randomized controlled trial vs. placebo, Fig. 1) "
            "reported variable outcomes. Here, C57BL/6 mice were fed quercetin for 8 weeks."
        ),
    )
    assert res.design == StudyDesign.IN_VIVO_ANIMAL
    assert res.scope == StudyScope.ANIMAL


def test_mixed_scope_covers_animal_plus_cell_reviews() -> None:
    res = classify_study_type(
        title="Preclinical Mechanisms of Berberine in Mice and HepG2 Cell Lines: A Systematic Review",
        abstract="We systematically reviewed in vivo mouse models and in vitro HepG2 cell culture studies.",
    )
    assert res.design == StudyDesign.SYSTEMATIC_REVIEW
    assert res.scope == StudyScope.MIXED


def test_inline_single_line_references_cutoff() -> None:
    single_line_body = (
        "Methods Male C57BL/6 mice were administered berberine orally for 6 weeks and hepatic triglycerides fell. "
        "References 1. Doe et al. Berberine for metabolic syndrome: a systematic review and meta-analysis "
        "of randomized controlled trials in human patients."
    )
    res = classify_study_type(
        title="Berberine Improves Liver Lipid Profiles",
        abstract="Berberine reduced hepatic steatosis in mice.",
        body_text=single_line_body,
    )
    assert res.design == StudyDesign.IN_VIVO_ANIMAL
    assert res.scope == StudyScope.ANIMAL


def test_cli_error_codes_batch_non_dict_guard_and_body_file_errors_replace(
    tmp_path: Path, capsys
) -> None:
    # 1. Missing file emits structured error JSON with "code"
    rc = main(["classify", "--input-json", str(tmp_path / "missing.json"), "--compact"])
    err = json.loads(capsys.readouterr().err)
    assert rc == 1
    assert err["ok"] is False
    assert err["code"] == "file_not_found"

    # 2. classify-batch rejects non-dict JSON lines cleanly with code
    bad_jsonl = tmp_path / "bad.jsonl"
    bad_jsonl.write_text("[1, 2, 3]\n", encoding="utf-8")
    rc = main(["classify-batch", str(bad_jsonl), "--compact"])
    err = json.loads(capsys.readouterr().err)
    assert rc == 1
    assert err["ok"] is False
    assert err["code"] == "invalid_input"

    # 3. --body-file tolerates invalid UTF-8 bytes via errors="replace"
    bad_utf8_body = tmp_path / "body.txt"
    bad_utf8_body.write_bytes(b"Methods\nMale C57BL/6 mice were treated with curcumin \xff\xfe in vivo.\n")
    rc = main(
        [
            "classify",
            "--title",
            "Curcumin in Mice",
            "--body-file",
            str(bad_utf8_body),
            "--compact",
        ]
    )
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["ok"] is True
    assert out["result"]["design"] == "in_vivo_animal"
    assert out["result"]["scope"] == "animal"


def test_cross_repo_source_archiver_html_verify_to_classifier(tmp_path: Path) -> None:
    source_archiver_src = Path(__file__).resolve().parents[2] / "source-archiver" / "src"
    if not source_archiver_src.is_dir():
        pytest.skip("sibling source-archiver checkout not present")

    sys.path.insert(0, str(source_archiver_src))
    try:
        from source_archiver.verify import verify as verify_archive
    finally:
        sys.path.pop(0)

    title = "Berberine Attenuates Hepatic Steatosis in High-Fat-Diet Wistar Rats"
    html = (
        "<!doctype html><html><head><title>Animal Study</title></head><body>"
        f"<article><h1>{title}</h1>"
        "<section><h2>Abstract</h2><p>Male Wistar rats fed a high-fat diet received oral berberine for 8 weeks. "
        "Results demonstrated significant reductions in hepatic triglyceride accumulation and oxidative stress markers."
        "</p></section>"
        "<section><h2>Methods</h2><p>Forty adult male Wistar rats were randomly divided into four experimental groups "
        "and administered berberine or vehicle daily by oral gavage for eight weeks. "
        + "Liver histology and serum biochemistry were evaluated in vivo. " * 20
        + "</p></section>"
        "<section><h2>References</h2><ol>"
        "<li>Doe J, Smith A. Berberine for type 2 diabetes: a systematic review and meta-analysis of randomized "
        "controlled trials in human patients. J Clin Nutr. 2024.</li>"
        "<li>Lee K, Park M. Efficacy of berberine in adult patients: a systematic review and meta-analysis. 2023.</li>"
        "</ol></section>"
        "</article></body></html>"
    )
    archive_path = tmp_path / "animal_study.html"
    archive_path.write_text(html, encoding="utf-8")
    text_out = tmp_path / "extracted_body.txt"

    verify_archive(
        archive_path,
        title=title,
        doi="",
        sha256=hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        text_out=text_out,
    )
    extracted_body = text_out.read_text(encoding="utf-8")
    assert "\nReferences\n" in extracted_body

    res = classify_study_type(
        title=title,
        abstract="Male Wistar rats received oral berberine for 8 weeks.",
        body_text=extracted_body,
    )
    assert res.design == StudyDesign.IN_VIVO_ANIMAL
    assert res.scope == StudyScope.ANIMAL
