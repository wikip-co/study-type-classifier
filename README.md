# study-type-classifier

[Published guide](https://wikip-co.github.io/study-type-classifier/) · [Component guide](lat.md/lat.md) · [Research handbook](https://wikip-co.github.io/wikip-research-project/)

[Architecture, commands, modules and behavior diagrams](docs/diagrams/README.md)

Standalone, zero-dependency Python library and CLI for classifying biomedical and scientific study types (`StudyDesign` + organism/population `StudyScope` + confidence + matched evidence).

## At a Glance

- **Inputs**: `title`, `abstract`, `publication_types`, `mesh_terms`, and optional `body_text` (via Python kwargs, CLI flags, JSON, or JSONL).
- **Pipeline**: Strip false-review phrases → split sentences safely around abbreviations (`et al.`, `e.g.`, `i.e.`) and drop prior/future-study sentences → trim `body_text` before multiline or inline `References`/`Bibliography` cutoffs → score `StudyDesign` (`publication_types` > `title` > `abstract` > pre-reference `body_text`) → detect `StudyScope` (`mesh_terms` excluding `"... as Topic"` + `title` + `abstract` + `body_text`).
- **Outputs**: `ClassificationResult` (label, `design`, `scope`, `confidence`, `is_specific`, `evidence`) or structured JSON (`{"ok": true, ...}` / `{"ok": false, "code": "...", "error": "..."}`).
- **Safety stops**: Never scores `StudyDesign` from `mesh_terms`, trims inline and multiline reference tails, enforces title review precedence over primary animal/cell cues, suppresses ambiguous `"adult"`/`"subject"` human scope on animal sentences, and guards CLI JSONL lines against non-object inputs.

## Why Not a Flat Regex?

Naive full-text regex classifiers misclassify papers when:
- A mouse/cell study concludes *"future randomized controlled trials are needed"* → falsely labeled an RCT.
- `References` or `Bibliography` (multiline or inline) cites a prior *"systematic review and meta-analysis"* → falsely labeled a meta-analysis.
- A citation sentence like *"Smith et al. (2022) conducted a randomized trial..."* splits on `et al.` → prior-study context leaks into the target study.
- Methods mention *"Institutional Review Board"* or *"peer review"* → falsely labeled a review.
- MeSH terms include `"Randomized Controlled Trials as Topic"` on a commentary or review.

## Signal Hierarchy & Classification Rules

| Dimension | Sources (highest → lowest weight) | Key Rules |
| --- | --- | --- |
| **`StudyDesign`** | `publication_types` → `title` → context-filtered `abstract` → pre-reference `body_text` | `mesh_terms` is **not** scored for `StudyDesign`. Explicit review designs in `title` (e.g., *"Berberine in Adult Male Wistar Rats: A Systematic Review"*) take precedence over primary animal/cell species cues unless the paper is a study protocol. |
| **`StudyScope`** | `mesh_terms` (excluding `"... as Topic"`) + `title` + `abstract` + `body_text` | Separates population/model (`human`, `animal`, `cell`, `computational`, `mixed`, `unknown`) from design. Suppresses `"adult(s)"` / `"subject(s)"` human cues in sentences containing animal species cues. Returns `StudyScope.MIXED` for strong `animal + cell` as well as `human + (animal or cell)`. |

Additional guards in `classifier.py`:
- **Inline + multiline body cutoff**: Trims `body_text` at the earliest of multiline headings (`#{1,6}` `References`, `Bibliography`, `Discussion`, `Acknowledgements`, `Funding`, `Conflicts of Interest`) or inline `References`/`Bibliography` boundaries.
- **Abbreviation-safe sentence splitting**: Protects `et al.`, `e.g.`, `i.e.`, `vs.`, `Dr.`, `Fig.`, `No.`, `Vol.`, `approx.`, `cf.`, `etc.` so prior-study filters (including `Author et al. (YYYY) performed/reported/...`) and sentence-level scope checks stay intact.
- **Multi-modifier RCT matching**: Matches `randomized` followed by up to 6 clinical modifiers (`double-blind`, `placebo-controlled`, `multicenter`, `parallel-group`, `phase II`, `two-arm`, etc.) + `trial`, while excluding `non-randomized` and `quasi-randomized`.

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

# Single classification from JSON (or stdin with -) or with --body-file (UTF-8 errors="replace")
study-type-classifier classify --input-json paper.json

# Batch JSONL classification (each non-empty line must be a JSON object)
study-type-classifier classify-batch papers.jsonl --compact
```

CLI errors emit structured JSON on stderr with a machine-readable `"code"` (`file_not_found`, `invalid_json`, `invalid_input`, `io_error`, or `unexpected_error`), including line-numbered `invalid_input` rejections for non-object JSONL entries.

## Tests & Evaluation Benchmark

```bash
uv run pytest -v
uv run python benchmarks/bench_eval.py
```

The benchmark suite evaluates exact accuracy, macro-F1, scope accuracy, and throughput on a golden dataset (including adversarial citation and future-work traps) against a flat-regex baseline.

## License

MIT
