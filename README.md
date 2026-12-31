# study-type-classifier

[Published guide](https://wikip-co.github.io/study-type-classifier/) · [Component guide](lat.md/lat.md) · [Research handbook](https://wikip-co.github.io/wikip-research-project/)

[Architecture, commands, modules and behavior diagrams](docs/diagrams/README.md)

Standalone, zero-dependency Python library and CLI for classifying biomedical and scientific study types (design + organism/population scope + confidence + matched evidence).

## Why Not a Flat Regex?

Naive full-text regex classifiers frequently misclassify papers when:
- A mouse/cell study concludes *"future randomized controlled trials are needed"* → falsely labeled an RCT.
- The **References** or **Discussion** cites a previous *"systematic review and meta-analysis"* → falsely labeled a meta-analysis.
- Methods mention *"Institutional Review Board"* or *"peer review"* → falsely labeled a review.
- MeSH terms include `"Randomized Controlled Trials as Topic"` on a commentary or review.

`study-type-classifier` uses a **field-weighted signal hierarchy** (`publication_types` > `title` > context-filtered `abstract` > `mesh_terms` > pre-reference `body_text`), filters prior/future-study sentences, separates `StudyDesign` from `StudyScope`, and returns inspectable evidence spans.

## Installation

```bash
uv sync

# Import into another project directly from GitHub:
uv add git+https://github.com/wikip-co/study-type-classifier.git
```

## Library Usage

```python
from study_type_classifier import classify_study_type

res = classify_study_type(
    title="Effects of Berberine on Glycemic Control in Wistar Rats",
    abstract="Male Wistar rats received berberine for 8 weeks. Future clinical trials are warranted.",
    mesh_terms=["Animals", "Rats, Wistar"],
)
print(res.label)       # "Animal Study: In Vivo"
print(res.design)      # StudyDesign.IN_VIVO_ANIMAL
print(res.scope)       # StudyScope.ANIMAL
print(res.confidence)  # 0.92
print(res.is_specific) # True
```

## CLI Usage

```bash
# Single classification via flags
study-type-classifier classify \
  --title "Curcumin Supplementation and CRP: A Systematic Review and Meta-Analysis" \
  --pub-type "Meta-Analysis" --pub-type "Systematic Review"

# Single classification from JSON (or stdin with -)
study-type-classifier classify --input-json paper.json

# Batch JSONL classification
study-type-classifier classify-batch papers.jsonl --compact
```

## Tests & Evaluation Benchmark

```bash
uv run pytest -v
uv run python benchmarks/bench_eval.py
```

The benchmark suite evaluates exact accuracy, macro-F1, scope accuracy, and throughput on a 40-case golden dataset (including adversarial citation/future-work traps) and compares directly against the legacy flat-regex baseline.

## License

MIT
