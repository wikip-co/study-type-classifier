from study_type_classifier.classifier import classify_study_type


def test_human_and_trial_plurals_in_review():
    for value in ("humans", "randomized controlled trials", "clinical trials"):
        assert classify_study_type(title="Systematic review of " + value).scope == "human"


def test_prior_animal_evidence_should_not_make_a_human_review_animal_only():
    result = classify_study_type(title="Systematic review of randomized controlled trials",
                                 abstract="Previously tested in vitro and in animal studies, its effects in humans are unclear.")
    assert result.scope == "mixed"


def test_combined_preclinical_methods_are_mixed():
    result = classify_study_type(title="Plant extracts in zebrafish: an in vitro, in vivo and in silico study")
    assert result.scope == "mixed"
    assert classify_study_type(title="A study in rats in vivo").scope == "animal"


def test_pmc_front_matter_does_not_hide_the_population():
    header = "PMCID: PMC1234 PMID: 9876 Abstract "
    intro = "Institution and affiliation. " * 180
    result = classify_study_type(title="Systematic review of a dietary intervention",
                                 body_text=intro+header+"Methods We included 12 trials in adult patients.")
    assert result.scope == "human"
    excluded = classify_study_type(title="Systematic review of a dietary intervention",
                                   body_text="Introduction\nReferences\n"+header+"Methods Patients were included.")
    assert excluded.scope == "unknown"


def test_review_exclusions_do_not_define_subjects():
    result = classify_study_type(title="Diet and skin ageing: a systematic review",
                                 abstract="We assessed human studies. We excluded non-human, topical or in vitro studies.")
    assert result.scope == "human"
    assert classify_study_type(title="Treatment in animals with cancer: a systematic review").scope == "animal"


def test_mixed_review_experiments():
    record = classify_study_type(title="A systematic review of plant extracts",
                                 abstract="Clinical, in vivo, and in vitro studies were gathered.")
    assert record.scope == "mixed"
    record = classify_study_type(title="In vitro studies: a systematic review",
                                 abstract="In vitro and in vitro studies were gathered.")
    assert record.scope == "cell"


def test_mixed_review_table_before_references():
    title = "Dietary studies: a systematic review"
    start = "Background. " * 400
    evidence = "In vitro data and clinical trials in human participants were included."
    assert classify_study_type(title=title, body_text=start + evidence).scope == "mixed"
    assert classify_study_type(title=title, body_text=start + "## References " + evidence).scope == "unknown"
    excluded = "In vitro studies were excluded. Clinical trials in human participants were included."
    assert classify_study_type(title=title, body_text=start + excluded).scope != "mixed"
