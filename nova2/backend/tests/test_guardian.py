import pytest

from nova_core.guardian import Assessment, normalize_public_domain


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("example.com", "example.com"),
        ("HTTPS://Example.COM/path?q=1", "example.com"),
        ("sub.example.co.uk", "sub.example.co.uk"),
        ("https://xn--bcher-kva.example", "xn--bcher-kva.example"),
    ],
)
def test_normalize_public_domain(value: str, expected: str) -> None:
    assert normalize_public_domain(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "localhost",
        "printer.local",
        "service.internal",
        "127.0.0.1",
        "https://user:pass@example.com",
        "not a domain",
        "example",
    ],
)
def test_normalize_public_domain_rejects_non_public_or_invalid_hosts(value: str) -> None:
    with pytest.raises(ValueError):
        normalize_public_domain(value)


def test_assessment_rejects_out_of_range_confidence() -> None:
    with pytest.raises(ValueError):
        Assessment.model_validate({
            "assessment": "inconclusive",
            "risk_level": "unknown",
            "confidence": 1.5,
        })


def test_assessment_rejects_unknown_verdict() -> None:
    with pytest.raises(ValueError):
        Assessment.model_validate({
            "assessment": "confirmed_criminal",
            "risk_level": "high",
            "confidence": 0.9,
        })
