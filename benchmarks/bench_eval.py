#!/usr/bin/env python3
"""Accuracy, macro-F1, scope accuracy, and throughput benchmark vs legacy flat-regex baseline."""

from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path
from typing import Any

from study_type_classifier import StudyDesign, classify_study_type

# Faithful reproduction of the legacy flat-regex classifier from research-tools/web-scraper/main.py
_LEGACY_PATTERNS: list[tuple[str, list[str]]] = [
    ("systematic_review_meta_analysis", [r"systematic\s+review.*meta[\-\s]?analysis", r"meta[\-\s]?analysis.*systematic\s+review"]),
    ("meta_analysis", [r"\bmeta[\-\s]?analysis\b"]),
    ("systematic_review", [r"\bsystematic\s+review\b"]),
    ("randomized_controlled_trial", [r"\brandomized\s+controlled\s+trial\b", r"\brandomised\s+controlled\s+trial\b", r"\brct\b"]),
    ("clinical_trial", [r"\bclinical\s+trial\b", r"\bcontrolled\s+trial\b"]),
    ("cohort_study", [r"\bcohort\s+study\b", r"\bprospective\s+study\b", r"\bretrospective\s+study\b"]),
    ("cross_sectional", [r"\bcross[\-\s]?sectional\b"]),
    ("case_control", [r"\bcase[\-\s]?control\b"]),
    ("observational", [r"\bobservational\s+study\b"]),
    ("in_vivo_animal", [r"\bin\s+vivo\b", r"\banimal\s+study\b", r"\banimal\s+model\b", r"\bmouse\s+model\b", r"\brat\s+model\b", r"\bmice\b.*\bstudy\b", r"\brats\b.*\bstudy\b"]),
    ("in_vitro_cell", [r"\bin\s+vitro\b", r"\bcell\s+line\b", r"\bcell\s+culture\b", r"\bcultured\s+cells\b"]),
    ("narrative_review", [r"\bnarrative\s+review\b"]),
    ("review", [r"\breview\b", r"\boverview\b"]),
    ("computational", [r"\bcomputational\b", r"\bin\s+silico\b", r"\bmolecular\s+docking\b", r"\bnetwork\s+pharmacology\b"]),
    ("case_report", [r"\bcase\s+report\b", r"\bcase\s+series\b"]),
]


def _legacy_classify(record: dict[str, Any]) -> str:
    pub_types = [pt.lower() for pt in (record.get("publication_types") or [])]
    if "meta-analysis" in pub_types and "systematic review" in pub_types:
        return "systematic_review_meta_analysis"
    if "meta-analysis" in pub_types:
        return "meta_analysis"
    if "systematic review" in pub_types:
        return "systematic_review"
    if "review" in pub_types:
        return "review"
    if "randomized controlled trial" in pub_types:
        return "randomized_controlled_trial"
    if "clinical trial" in pub_types:
        return "clinical_trial"
    if "case reports" in pub_types:
        return "case_report"
    if "observational study" in pub_types:
        return "observational"

    combined = " ".join(
        [
            str(record.get("title") or "").lower(),
            str(record.get("abstract") or "").lower(),
            " ".join(pub_types),
            " ".join(str(m).lower() for m in (record.get("mesh_terms") or [])),
            str(record.get("body_text") or "").lower(),
        ]
    )
    for design, patterns in _LEGACY_PATTERNS:
        for pat in patterns:
            if re.search(pat, combined, re.IGNORECASE):
                return design
    return "research_article"


def _macro_f1(y_true: list[str], y_pred: list[str]) -> float:
    labels = sorted(set(y_true) | set(y_pred))
    f1s: list[float] = []
    for label in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == label and p == label)
        fp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t != label and p == label)
        fn = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == label and p != label)
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        f1s.append(f1)
    return round(sum(f1s) / len(f1s), 4) if f1s else 0.0


def evaluate(dataset_path: Path, *, throughput_rounds: int = 100) -> dict[str, Any]:
    records = [
        json.loads(line)
        for line in dataset_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    y_true_design = [r["expected_design"] for r in records]
    y_true_scope = [r["expected_scope"] for r in records]

    new_pred_design: list[str] = []
    new_pred_scope: list[str] = []
    legacy_pred_design: list[str] = []
    new_errors: list[dict[str, Any]] = []
    legacy_errors: list[dict[str, Any]] = []

    for r in records:
        res = classify_study_type(
            title=r.get("title", ""),
            abstract=r.get("abstract", ""),
            publication_types=r.get("publication_types", ()),
            mesh_terms=r.get("mesh_terms", ()),
            body_text=r.get("body_text", ""),
        )
        new_pred_design.append(str(res.design))
        new_pred_scope.append(str(res.scope))
        if str(res.design) != r["expected_design"]:
            new_errors.append(
                {"id": r["id"], "expected": r["expected_design"], "predicted": str(res.design)}
            )

        leg = _legacy_classify(r)
        legacy_pred_design.append(leg)
        if leg != r["expected_design"]:
            legacy_errors.append(
                {"id": r["id"], "expected": r["expected_design"], "predicted": leg}
            )

    # Throughput benchmark
    t0 = time.perf_counter()
    for _ in range(throughput_rounds):
        for r in records:
            classify_study_type(
                title=r.get("title", ""),
                abstract=r.get("abstract", ""),
                publication_types=r.get("publication_types", ()),
                mesh_terms=r.get("mesh_terms", ()),
                body_text=r.get("body_text", ""),
            )
    elapsed_s = time.perf_counter() - t0
    total_docs = throughput_rounds * len(records)

    n = len(records)
    new_acc = round(sum(t == p for t, p in zip(y_true_design, new_pred_design, strict=True)) / n, 4)
    scope_acc = round(sum(t == p for t, p in zip(y_true_scope, new_pred_scope, strict=True)) / n, 4)
    legacy_acc = round(sum(t == p for t, p in zip(y_true_design, legacy_pred_design, strict=True)) / n, 4)

    return {
        "dataset_size": n,
        "distinct_designs": len(Counter(y_true_design)),
        "available_designs": len(StudyDesign),
        "study_type_classifier": {
            "design_accuracy": new_acc,
            "design_macro_f1": _macro_f1(y_true_design, new_pred_design),
            "scope_accuracy": scope_acc,
            "errors": new_errors,
            "throughput_docs_per_sec": round(total_docs / elapsed_s, 1) if elapsed_s > 0 else 0.0,
        },
        "legacy_flat_regex_baseline": {
            "design_accuracy": legacy_acc,
            "design_macro_f1": _macro_f1(y_true_design, legacy_pred_design),
            "errors": legacy_errors,
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    new = report["study_type_classifier"]
    leg = report["legacy_flat_regex_baseline"]
    lines = [
        "# study-type-classifier Benchmark Report",
        "",
        f"Dataset: **{report['dataset_size']}** labeled papers across **{report['distinct_designs']}** study designs.",
        "",
        "| Classifier | Design Accuracy | Macro-F1 | Scope Accuracy | Throughput (docs/s) | Errors |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        f"| **study-type-classifier** | {new['design_accuracy']:.1%} | {new['design_macro_f1']:.4f} | {new['scope_accuracy']:.1%} | {new['throughput_docs_per_sec']} | {len(new['errors'])} |",
        f"| legacy flat-regex baseline | {leg['design_accuracy']:.1%} | {leg['design_macro_f1']:.4f} | n/a | n/a | {len(leg['errors'])} |",
    ]
    if new["errors"]:
        lines.extend(["", "## study-type-classifier Errors", ""])
        for err in new["errors"]:
            lines.append(f"- `{err['id']}`: expected `{err['expected']}`, got `{err['predicted']}`")
    if leg["errors"]:
        lines.extend(["", "## Legacy Baseline Errors (Fixed by New Classifier)", ""])
        for err in leg["errors"]:
            lines.append(f"- `{err['id']}`: expected `{err['expected']}`, got `{err['predicted']}`")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run labeled accuracy & throughput benchmark.")
    parser.add_argument(
        "--dataset",
        default=str(Path(__file__).with_name("golden_dataset.jsonl")),
        help="Path to labeled JSONL dataset.",
    )
    parser.add_argument("--rounds", type=int, default=100, help="Throughput benchmark rounds.")
    parser.add_argument("--min-accuracy", type=float, default=0.0, help="Fail if accuracy drops below threshold.")
    parser.add_argument("--output-json", help="Optional path to write JSON report.")
    parser.add_argument("--output-md", help="Optional path to write Markdown report.")
    args = parser.parse_args()

    report = evaluate(Path(args.dataset), throughput_rounds=args.rounds)
    md = render_markdown(report)

    if args.output_json:
        out_json = Path(args.output_json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.output_md:
        out_md = Path(args.output_md)
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(md, encoding="utf-8")

    print(md)
    if report["study_type_classifier"]["design_accuracy"] < args.min_accuracy:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
