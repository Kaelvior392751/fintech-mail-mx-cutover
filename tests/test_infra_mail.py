import pytest

from src.infra_mail import MxRecord, choose_cutover


def test_fintech_cutover_sends_primary_first() -> None:
    records = (MxRecord("@", "backup.example", 20), MxRecord("@", "primary.example", 10))

    ordered = choose_cutover(records)

    assert [record.content for record in ordered] == ["primary.example", "backup.example"]


def test_cutover_rejects_negative_priority() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        choose_cutover((MxRecord("@", "invalid.example", -1),))
