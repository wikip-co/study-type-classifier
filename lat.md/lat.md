# study-type-classifier

Distinguish study design from the population or biological setting of a result.

## Operating rule

Use the design and scope together. A review can describe prior laboratory findings without directly testing them. Preserve uncertainty when evidence conflicts.

Start at [[src/study_type_classifier/classifier.py#classify_study_type]]. See the [system handbook](https://wikip-co.github.io/wikip-research-project/) for handoffs and [component diagrams](https://github.com/wikip-co/study-type-classifier/tree/main/docs/diagrams) for the local flow.

## Verification

Compare the title, abstract and publication type signals. Check whether a change turns a methods description into a finding.

Follow [[tests/test_classifier.py]] for the corresponding check or workflow.

## Explore

Trace one operation across the commands and the component diagrams.

- [[operation|Distinguish design from scope]]
- [[diagrams|Architecture and behavior]]
- [All components](https://wikip-co.github.io/wikip-research-project/repositories/)
