import json

from scripts.local_llm import evidence, inspect_claims, prompt


def test_synthetic_scope():
    case = evidence("burst")
    assert set(case) == {"w60", "w300", "w900", "packets", "detector"}
    for key in ["annotation", "filename", "verdict_value", "address", "notes"]:
        assert key not in prompt("partial", 1)
    assert evidence("partial")["w900"]["partial"]


def test_checks_do_not_treat_valid_json_as_evidence():
    obj = {
        "observation": "w60 exact=0",
        "hypothesis": "Uncertain.",
        "missing": "Incomplete history.",
        "check": "Check earlier records.",
        "sources": ["w60"],
    }

    def check(**fields):
        return inspect_claims(json.dumps(obj | fields), "partial")

    assert all(check().values())
    assert not check(sources=["unknown"])["refs"]
    assert not check(observation="w60 exact=10")["count"]
    assert not check(missing="Logs")["partial"]
    assert not check(verdict="Benign")["schema"]
    assert not inspect_claims("broken", "burst")["schema"]
