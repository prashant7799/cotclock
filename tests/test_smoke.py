from cotclock import main


def test_main_says_hello(capsys) -> None:
    main()
    assert "cotclock" in capsys.readouterr().out
