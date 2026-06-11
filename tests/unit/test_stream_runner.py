# AI Generated Start
from xagent.m8_sandbox.stream_runner import parse_progress_line, write_progress_file


def test_parse_progress_line():
    assert parse_progress_line("XAGENT_PROGRESS pct=42 msg=epoch 2/5") == {
        "pct": 42,
        "message": "epoch 2/5",
    }
    assert parse_progress_line(" 67%|██████░░░░| training") == {"pct": 67, "message": "67%|██████░░░░| training"}


def test_write_progress_file(tmp_path):
    p = tmp_path / "progress.json"
    write_progress_file(p, 50, "half")
    assert "50" in p.read_text(encoding="utf-8")
# AI Generated End
