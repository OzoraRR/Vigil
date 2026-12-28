"""Regression checks for the closed-case analyst walkthrough."""

from unittest.mock import Mock

import pytest

from scripts.ai_acceptance import PROBES, evaluate, score
from scripts.validation_study import scenarios
from vigil import advice as a


def directional(src, dst):
    row = dict(scenarios())["equal_p95"].model_dump()
    for key in a.WINDOWS:
        row[key].update(src=src, dst=dst, unique=src + dst)
    return a.Evidence.model_validate(row)


@pytest.mark.parametrize(
    ("src", "dst", "expected"),
    [
        (0, 0, None),
        (1, 0, None),
        (0, 1, None),
        (3, 2, None),
        (258, 257, None),
        (80, 41, None),
        (2, 0, "client_jobs"),
        (0, 2, "service_demand"),
        (4, 2, "client_jobs"),
        (40, 80, "service_demand"),
        (4, 4, None),
    ],
)
def test_directional_evidence_is_symmetric(src, dst, expected):
    e = directional(src, dst)
    choices = a.investigation_choices(e)
    if expected:
        assert [row.hypothesis for row in choices] == [expected]
    else:
        generate = Mock()
        assert not choices
        assert evaluate(e, generate, previous=False) == ("N", 0)
        generate.assert_not_called()


def test_discarded_but_valid_claim_cannot_override_priority():
    e = dict(scenarios())["sustained"]
    by_source = {row.source: row.model_dump_json() for row in a.candidates(e)}
    assert a.validate(by_source["w60.src"], e).hypothesis == "client_jobs"
    generate = Mock(side_effect=[by_source["w60.src"], by_source["w300.exact"]])
    result = a.review(e, generate, closed=True, constrained=True)
    assert generate.call_count == 2 and result.reasons == ("semantic",)
    assert result.sources == ("w300.exact",)
    assert "retries" in result.check and "timing" in result.missing
    assert (
        "w900.exact" not in generate.call_args.args[1]["properties"]["source"]["enum"]
    )
    # A longer duplicate citation must also be rejected even on retry.
    generate = Mock(return_value=by_source["w900.exact"])
    result = a.review(e, generate, closed=True, constrained=True)
    assert result.reasons == ("semantic", "semantic") and result.mode == "backend_only"
    assert not result.sources and result.check is None


def test_partial_coverage_is_visible_with_direct_flow_evidence():
    e = dict(scenarios())["limited"]
    choices = a.investigation_choices(e)
    assert [r.hypothesis for r in choices] == ["transfer"]
    result = a.review(
        e,
        Mock(return_value=choices[0].model_dump_json()),
        closed=True,
        constrained=True,
    )
    assert result.sources == ("packets.observed", "packets.benign_p95")
    assert "Incomplete history: w60, w300, w900." in result.missing


def test_fifteen_minute_repeat_yields_to_strong_recent_direction():
    e = directional(34, 2)
    row = e.model_dump()
    row["w900"].update(src=36, dst=4, exact=2, unique=38)
    e = a.Evidence.model_validate(row)
    assert len(a.candidates(e)) == 2
    assert [r.source for r in a.investigation_choices(e)] == ["w60.src"]


def test_synthetic_cases_have_a_defensible_first_check():
    fixtures = dict(scenarios())
    for name, expected in PROBES.items():
        e = fixtures[name]
        choices = a.investigation_choices(e)
        assert len({r.check for r in choices}) == len(choices)
        assert bool(choices) == (expected != "N")
        assert set(choices) <= set(a.candidates(e))
        for row in choices:
            code, calls = evaluate(
                e, Mock(return_value=row.model_dump_json()), previous=False
            )
            assert code in expected and calls == 1


def test_rubric_must_cover_every_case():
    with pytest.raises(ValueError):
        score(["C", "T"], ["C"])
    assert score(["RC", "T", "N"], ["C", "G", "N"]) == 2
