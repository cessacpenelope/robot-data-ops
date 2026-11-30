"""End-to-end: synthetic data -> CSV -> QA -> dashboard."""

from robot_data_ops import cli, qa, synth
from robot_data_ops.models import Episode, read_csv, write_csv


def test_csv_round_trip(tmp_path):
    _, episodes, _ = synth.generate(weeks=1, seed=1)
    write_csv(tmp_path / "e.csv", episodes[:50])
    back = read_csv(tmp_path / "e.csv", Episode)
    assert back == episodes[:50]


def test_synth_is_reproducible():
    a = synth.generate(weeks=1, seed=3)[1]
    b = synth.generate(weeks=1, seed=3)[1]
    assert [e.episode_id for e in a] == [e.episode_id for e in b]
    assert [e.duration_s for e in a] == [e.duration_s for e in b]


def test_synthetic_problems_are_detectable():
    sessions, episodes, plan = synth.generate(seed=7)
    qa.evaluate(episodes)
    reasons = {e.reject_reason for e in episodes}
    assert {"missing_stream", "clock_skew", "frame_drops", "task_failed"} <= reasons


def test_cli_end_to_end(tmp_path, capsys):
    data, out = tmp_path / "data", tmp_path / "report.html"
    assert cli.main(["synth", "--out", str(data), "--weeks", "2"]) == 0
    assert cli.main(["qa", "--data", str(data)]) == 0
    assert "reject reason" in capsys.readouterr().out
    assert cli.main(["report", "--data", str(data), "--out", str(out), "--synthetic"]) == 0
    html = out.read_text()
    assert html.startswith("<!DOCTYPE html>")
    assert "Needs attention" in html and "Synthetic data" in html
