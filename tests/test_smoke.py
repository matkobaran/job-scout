import job_scout


def test_package_imports() -> None:
    assert job_scout.__version__


def test_main_runs(capsys) -> None:
    job_scout.main()
    assert "job-scout" in capsys.readouterr().out
