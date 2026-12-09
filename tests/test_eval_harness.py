from evals.run_eval import main


def test_harness_runs_offline(tmp_path):
    assert main(["--provider", "reference", "--only", "binary_search,calc", "--out", str(tmp_path)]) == 0
    md = next(tmp_path.glob("*.md")).read_text()
    assert "| agent | **2/2 (100%)**" in md


def test_update_readme(tmp_path):
    from evals.run_eval import update_readme

    readme = tmp_path / "README.md"
    readme.write_text("a\n<!-- RESULTS:START -->\nold\n<!-- RESULTS:END -->\nb\n")
    update_readme(readme, "| new |\n")
    assert readme.read_text() == "a\n<!-- RESULTS:START -->\n| new |\n<!-- RESULTS:END -->\nb\n"


def test_harness_errors_abort_without_writing(tmp_path, monkeypatch):
    import evals.run_eval as ev

    def boom(*a, **k):
        raise RuntimeError("sandbox exploded")

    monkeypatch.setattr(ev, "run_python_tests", boom)
    assert ev.main(["--provider", "reference", "--only", "binary_search", "--out", str(tmp_path)]) == 2
    assert not list(tmp_path.glob("*"))
