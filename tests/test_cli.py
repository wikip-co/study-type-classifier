from __future__ import annotations

import json
from pathlib import Path

from study_type_classifier.cli import main


def test_cli_classify_flags_and_compact(capsys) -> None:
    code = main(
        [
            "classify",
            "--title",
            "Ashwagandha for Stress: A Randomized Double-Blind Placebo-Controlled Trial",
            "--abstract",
            "Sixty adults were randomized to ashwagandha extract or placebo for 8 weeks.",
            "--mesh",
            "Humans",
            "--compact",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert "\n" not in captured.out.strip()
    payload = json.loads(captured.out)
    assert payload["ok"] is True
    assert payload["result"]["design"] == "randomized_controlled_trial"
    assert payload["result"]["scope"] == "human"


def test_cli_classify_input_json_file(tmp_path: Path, capsys) -> None:
    src = tmp_path / "paper.json"
    src.write_text(
        json.dumps(
            {
                "title": "Ginger Extract in Diabetic Rats",
                "abstract": "Sprague-Dawley rats received ginger extract in vivo.",
                "mesh_terms": ["Animals", "Rats"],
            }
        ),
        encoding="utf-8",
    )
    code = main(["classify", "--input-json", str(src)])
    captured = capsys.readouterr()
    assert code == 0
    payload = json.loads(captured.out)
    assert payload["result"]["design"] == "in_vivo_animal"


def test_cli_classify_batch_jsonl(tmp_path: Path, capsys) -> None:
    batch = tmp_path / "papers.jsonl"
    batch.write_text(
        "\n".join(
            [
                json.dumps({"id": "p1", "title": "Vitamin C: An Umbrella Review"}),
                json.dumps({"id": "p2", "title": "Rare Liver Injury After Herb Use: A Case Report"}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    code = main(["classify-batch", str(batch), "--compact"])
    captured = capsys.readouterr()
    assert code == 0
    payload = json.loads(captured.out)
    assert payload["result"]["count"] == 2
    assert payload["result"]["items"][0]["id"] == "p1"
    assert payload["result"]["items"][0]["design"] == "umbrella_review"
    assert payload["result"]["items"][1]["design"] == "case_report"
