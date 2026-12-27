import json
from http.client import IncompleteRead
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from scripts.prompt_study import case_data
from scripts.validation_study import scenarios
from vigil.advice import Evidence, Rejected, review, validate


def evidence(case="burst"):
    return Evidence.model_validate(case_data(case))


def claim(**changes):
    return json.dumps(
        {
            "source": "w60.exact",
            "value": 72,
            "unit": "flows",
            "hypothesis": "polling",
            "check": "schedule",
        }
        | changes
    )


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        ("{", "schema"),
        ("[]", "schema"),
        (" " * 4097, "schema"),
        ('{"value":72,"value":73}', "schema"),
        (claim(value=True), "schema"),
        (claim(value="72"), "schema"),
        (claim(value=72.5), "schema"),
        (claim(unknown="other"), "schema"),
        (claim(source="endpoint.ip"), "evidence"),
        (claim(source="w3600.dst"), "evidence"),
        (claim(value=73), "numeric"),
        (claim(value=174), "numeric"),
        (claim(unit="packets"), "semantic"),
        (claim(check="transfer_logs"), "semantic"),
        (claim(hypothesis="capture_gap", check="capture_logs"), "semantic"),
        (claim(verdict="Benign"), "policy"),
        (claim(observation="edited"), "policy"),
        (claim(check="execute"), "policy"),
        (claim(hypothesis="Benign"), "policy"),
    ],
)
def test_fail_closed(raw, reason):
    with pytest.raises(Rejected, match=reason):
        validate(raw, evidence())


def test_retry_with_safe_feedback_only():
    generate = Mock(side_effect=[claim(hypothesis="PRIVATE_PAYLOAD"), claim()])
    result = review(evidence(), generate, closed=True)
    assert result.mode == "validated_selection" and result.reasons == ("policy",)
    assert result.sources == ("w60.exact",) and result.check
    assert generate.call_count == 2
    retry = generate.call_args.args[0]
    assert "Correction:" in retry and "PRIVATE_PAYLOAD" not in retry


@pytest.mark.parametrize(
    "fault",
    [
        TimeoutError(),
        ConnectionError(),
        IncompleteRead(b""),
        RuntimeError(),
        "invalid",
        claim(value=0),
    ],
)
def test_bound_and_fallback(fault):
    generate = Mock(side_effect=[fault, fault, claim()])
    result = review(evidence("partial"), generate, closed=True)
    assert generate.call_count == 2 and len(result.reasons) == 2
    assert result.mode == "backend_only"
    assert result.check is result.hypothesis is None
    assert "Incomplete history: w300, w900" in result.missing
    assert result.observation == evidence("partial").facts()


def test_independent_review():
    generate = Mock()
    with pytest.raises(PermissionError):
        review(evidence(), generate, closed=False)
    generate.assert_not_called()


def test_input_never_contains_metadata():
    for key in ["annotation", "address", "note", "verdict", "filename"]:
        with pytest.raises(ValidationError):
            Evidence.model_validate(case_data("burst") | {key: "private"})
    with pytest.raises(ValidationError):
        Evidence.model_validate(case_data("overlap"))
    assert dict(scenarios())["overlap_corrected"].w900.unique == 39
    data = case_data("burst")
    data["detector"]["threshold"] = float("nan")
    with pytest.raises(ValidationError):
        Evidence.model_validate(data)


@pytest.mark.parametrize(
    ("case", "source", "value", "hypothesis", "check"),
    [
        ("source", "w60.src", 57, "client_jobs", "processes"),
        ("destination", "w60.dst", 93, "service_demand", "service_logs"),
        ("partial", "w300.exact", 0, "capture_gap", "capture_logs"),
        ("quiet", "packets.observed", 850, "transfer", "transfer_logs"),
        ("sustained", "w300.exact", 6, "polling", "schedule"),
    ],
)
def test_supported_claims(case, source, value, hypothesis, check):
    generate = Mock(
        return_value=claim(
            source=source,
            value=value,
            unit="packets" if case == "quiet" else "flows",
            hypothesis=hypothesis,
            check=check,
        )
    )
    result = review(evidence(case), generate, closed=True)
    assert generate.call_count == 1 and not result.reasons and result.check
    assert source in result.sources
    if case == "partial":
        assert "Incomplete history: w300, w900" in result.missing
    if case == "quiet":
        assert "incomplete" not in result.missing.lower()


def test_no_inference_from_zero_or_equal_percentile():
    with pytest.raises(Rejected, match="semantic"):
        validate(
            claim(value=0, hypothesis="capture_gap", check="capture_logs"),
            evidence("quiet"),
        )
    with pytest.raises(Rejected, match="semantic"):
        validate(
            claim(
                source="packets.observed",
                value=40,
                unit="packets",
                hypothesis="transfer",
                check="transfer_logs",
            ),
            dict(scenarios())["equal_p95"],
        )


def test_retry_is_constrained_but_revalidated():
    e = evidence("destination")
    generate = Mock(
        side_effect=[
            claim(),
            claim(
                source="w60.dst",
                value=92,
                hypothesis="service_demand",
                check="service_logs",
            ),
        ]
    )
    result = review(e, generate, closed=True)
    schema = generate.call_args.args[1]["properties"]
    assert schema["source"]["enum"] == ["w60.dst"]
    assert schema["check"]["enum"] == ["service_logs"]
    assert result.mode == "backend_only" and result.reasons == ("numeric", "numeric")


def test_generic_feedback_keeps_original_schema():
    generate = Mock(side_effect=["invalid", claim()])
    result = review(evidence(), generate, closed=True, guided=False)
    assert result.mode == "validated_selection"
    assert generate.call_args_list[0].args[1] == generate.call_args_list[1].args[1]


def test_legacy_free_text_cannot_bypass_claim_schema():
    raw = json.dumps(
        {
            "hypothesis": "The hosts are identical.",
            "missing": "None",
            "check": "Compare PCA with packet percentile.",
            "sources": ["w60"],
        }
    )
    with pytest.raises(Rejected):
        validate(raw, evidence())


def test_unrelated_capture_flag_and_wrong_field_fail():
    with pytest.raises(Rejected, match="semantic"):
        validate(
            claim(value=0, hypothesis="capture_gap", check="capture_logs"),
            evidence("partial"),
        )
    with pytest.raises(Rejected, match="semantic"):
        validate(claim(source="w60.dst", value=84), evidence())
