# study-type-classifier diagrams

Design and biological scope answer different questions. A scope label alone cannot establish clinical efficacy.

[Source entry point](../../src/study_type_classifier/classifier.py) · [Research atlas](https://agent.wikip.co/research-controller-and-repository-atlas/) · Reviewed December 31, 2026

[Architecture](#architecture) · [Flowchart](#flowchart) · [State machine](#state-machine) · [CLI architecture](#cli-architecture) · [Module map](#module-map) · [Checked statechart](#checked-statechart)

## Architecture

[![study-type-classifier — Components and information flow](architecture.png)](architecture.svg)

[Open SVG](architecture.svg) · [Editable source](architecture.json)

## Flowchart

[![study-type-classifier — Decisions in a single operation](flow.png)](flow.svg)

[Open SVG](flow.svg) · [Editable source](flow.mmd)

## State machine

[![study-type-classifier — Events that change the lifecycle state](lifecycle.png)](lifecycle.svg)

[Open SVG](lifecycle.svg) · [Editable source](lifecycle.mmd)

## CLI architecture

[![study-type-classifier — Entry points, clients and outputs](cli.png)](cli.svg)

[Open SVG](cli.svg) · [Editable source](cli.json)

## Module map

[![study-type-classifier — Selected dependencies and file relationships](modules.png)](modules.svg)

[Open SVG](modules.svg) · [Editable source](modules.json)

## Checked statechart

[![study-type-classifier — One bounded decision with explicit failure paths](statechart.png)](statechart.svg)

[Open SVG](statechart.svg) · [Editable source](statechart.mmd)

The DesignPath model only reaches “Emit classification” when the prerequisite (validRecord) and the final check both hold. It treats external results as inputs and omits process crashes and concurrent writers. TLC checks this abstraction. Run the code tests separately.

[TLA+ model](DesignPath.tla) · [Config](DesignPath.cfg) · [View](DesignPath.mjs) · [TLC report](verification.txt)

Generated with [diagram-generator](https://github.com/anthonyrussano/diagram-generator/tree/6d75738) using spec, Mermaid and the integrated statechart runtime.
