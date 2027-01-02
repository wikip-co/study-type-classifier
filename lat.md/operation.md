# Distinguish design from scope

The `classify` and `classify-batch` commands in [[src/study_type_classifier/cli.py]] pass title, abstract, publication types, MeSH terms, and optional body text to the classifier.

- **Clean text**: [[src/study_type_classifier/classifier.py#classify_study_type]] strips false-review phrases, splits sentences without breaking on `et al.`, `e.g.`, or `i.e.`, drops prior/future-study sentences (including `Author et al. (YYYY) performed/reported/...`), and trims `body_text` at the earliest multiline (`#{1,6}`) or inline `References`/`Bibliography` cutoff.
- **Score design**: Weights `publication_types` > `title` > filtered `abstract` > pre-reference `body_text`. Multi-modifier RCT patterns match up to 6 modifiers (`non-randomized`/`quasi-randomized` excluded), and explicit review titles outrank primary animal/cell cues unless the record is a study protocol.
- **Detect scope**: `_detect_scope` combines `mesh_terms` (excluding `"... as Topic"`) with title, abstract, and body cues. It suppresses `"adult(s)"`/`"subject(s)"` human cues on animal-species sentences and assigns `StudyScope.MIXED` when strong `animal + cell` or `human + (animal or cell)` cues coexist.
- **Fail cleanly**: `--body-file` decodes with `errors="replace"`, `classify-batch` rejects non-object JSONL lines, and CLI failures return `{"ok": false, "code": "...", "error": "..."}`.

## Troubleshooting and verification

Reduce any disputed classification to a minimal fixture before editing regex rules or weights.

- **Cited-study leakage**: Check whether `References`/`Bibliography` appears inline or with deeper Markdown headings, and test abbreviation-heavy sentences (`et al.`, `e.g.`, `i.e.`) against prior-study filtering.
- **Animal review mislabels**: Confirm the review term is in `title` so review precedence applies while `scope` stays `animal` (and `"adult"` does not trigger `human`/`mixed` alongside species cues).
- **Singular/plural & mixed scope**: Verify population changes against [[tests/test_plural_scope.py]] and [[tests/test_classifier.py]].
- **Downstream boundary**: A classifier label describes study design and biological scope only; it never establishes intervention efficacy or patient outcomes.

See [[diagrams|the system views]] and [[lat|the component overview]].
