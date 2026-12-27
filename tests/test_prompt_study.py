import json

import pytest

from scripts.local_llm import prompt
from scripts.prompt_study import (
    ARMS,
    CASES,
    WINDOWS,
    assemble,
    case_data,
    facts,
    make_input,
)


@pytest.mark.parametrize("case", CASES)
def test_nested_counts(case):
    data = case_data(case)
    last = [0] * 4
    for w in WINDOWS:
        row = data[w]
        values = [row[k] for k in ["exact", "src", "dst", "unique"]]
        a, b, c, d = values
        assert max(b, c) <= d <= b + c - a
        assert all(x <= y for x, y in zip(last, values, strict=True))
        last = values
    assert len(facts(data)) <= 500


@pytest.mark.parametrize("arm", ARMS)
def test_scope_and_response_ownership(arm):
    text, schema = make_input("limited", arm)
    assert "w60" in text and "w900" in text and "w3600" not in text
    assert "annotation" not in text and "filename" not in text
    assert ("observation" in schema["properties"]) == (arm not in {"D", "E"})
    assert "w60 exact=8," not in text or arm in ("C", "E")
    if arm == "control":
        assert make_input("burst", arm)[0] == prompt("burst", 1)


def test_model_cannot_replace_observations():
    obj = {
        "hypothesis": "Uncertain",
        "missing": "Logs",
        "check": "Check schedule",
        "sources": ["w60"],
    }
    for arm in ("D", "E"):
        answer = assemble("limited", arm, json.dumps(obj))
        assert "w60 exact=4 flows" in answer.observation
        assert "88 packets" in answer.observation
        assert answer.observation.count("incomplete history") == 3
        with pytest.raises(ValueError):
            assemble("limited", arm, json.dumps(obj | {"observation": "Fabricated"}))
        assert (
            "w60 exact=0 flows" in assemble("quiet", arm, json.dumps(obj)).observation
        )


def test_original_control_reproduced_without_example_leakage():
    for case in ("burst", "sustained", "partial"):
        assert make_input(case, "control")[0] == prompt(case, CASES.index(case) + 1)
    for case in CASES:
        for arm in ARMS:
            text, _ = make_input(case, arm)
            user = text.split("<|im_start|>user\n")[1]
            assert "Example:" not in user
            if arm in ("D", "E"):
                assert facts(case_data(case)) in user
            else:
                assert json.dumps(case_data(case), separators=(",", ":")) in user


def test_zero_exact_is_neither_missing_nor_zero_union():
    target = facts(case_data("destination")).splitlines()[0]
    assert target == "w60 exact=0 flows, src=1 flows, dst=93 flows, union=94 flows"
    quiet = facts(case_data("quiet")).splitlines()[0]
    assert "exact=0 flows" in quiet and "union=0 flows" in quiet
    assert "incomplete" not in quiet
