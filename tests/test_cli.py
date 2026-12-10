import pytest

from cotclock.cli import main


def test_help_lists_the_fetch_command(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["--help"])
    assert "fetch" in capsys.readouterr().out
