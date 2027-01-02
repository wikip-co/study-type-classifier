# study-type-classifier

Separate study design from biological or population scope using field-weighted signals and context-filtered text.

## Operating rule

Score design from publication types, title, filtered abstract, and pre-reference body; score scope separately using text and MeSH terms without `"as Topic"` noise.

- Start at [[src/study_type_classifier/classifier.py#classify_study_type]] for design scoring, review precedence, and scope detection.
- Check [[src/study_type_classifier/cli.py]] for single/batch CLI handling and structured error codes.
- See the [system handbook](https://wikip-co.github.io/wikip-research-project/) for handoffs and [component diagrams](https://github.com/wikip-co/study-type-classifier/tree/main/docs/diagrams) for local views.

## Safety stops and invariants

Keep cited literature, ambiguous population nouns, and malformed batch inputs from corrupting study labels.

- **Design vs. MeSH boundary**: `mesh_terms` informs `StudyScope` only (excluding `"... as Topic"` descriptors) and never scores `StudyDesign`.
- **Inline & multiline reference cutoff**: `_extract_body_signal_window` stops at the earliest multiline heading (`#{1,6}`) or inline `References`/`Bibliography` boundary.
- **Title review precedence**: Explicit systematic review or meta-analysis titles outrank primary animal/cell cues (unless the paper is a study protocol) while retaining `scope: animal` (or `cell`/`mixed`).
- **Scope & RCT accuracy**: Multi-modifier RCT rules exclude `non-randomized`/`quasi-randomized`; `"adult(s)"`/`"subject(s)"` human cues are suppressed in animal-species sentences; `StudyScope.MIXED` covers `animal + cell` as well as `human + (animal or cell)`.
- **Sentence & CLI guards**: `_split_sentences` protects `et al.`, `e.g.`, and `i.e.`; `--body-file` reads UTF-8 with `errors="replace"`; `classify-batch` rejects non-dict JSONL lines and emits structured `"code"` errors.

## Verification

Compare title, abstract, pre-reference body, and MeSH fixtures independently before tuning any pattern weight.

Follow [[tests/test_classifier.py]] and [[tests/test_plural_scope.py]] for design, scope, and adversarial citation checks.

## Explore

Trace one classification across commands, scoring functions, and component diagrams.

- [[operation|Distinguish design from scope]]
- [[diagrams|Architecture and behavior]]
- [All components](https://wikip-co.github.io/wikip-research-project/repositories/)
