from pathlib import Path

from haircut_cli.__main__ import main


def test_cli_demo_export_json(tmp_path: Path):
    code = main(["--demo", "--export", "json", "--output", str(tmp_path)])
    assert code == 0
    assert (tmp_path / "haircut_metrics.json").exists()
    assert not (tmp_path / "haircut_metrics.csv").exists()
