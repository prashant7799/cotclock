import json
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "legacy_fo_sample.json"


def load_fixture() -> list[dict[str, str]]:
    return json.loads(FIXTURE.read_text())


def test_fixture_has_25_weeks_of_gold_and_wti() -> None:
    rows = load_fixture()
    assert len(rows) == 50
    assert {row["cftc_contract_market_code"] for row in rows} == {"088691", "067651"}


def test_the_api_sends_every_value_as_text() -> None:
    rows = load_fixture()
    assert all(isinstance(value, str) for row in rows for value in row.values())
