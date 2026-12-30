import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from ffmpeg_quality_metrics import gui
from ffmpeg_quality_metrics.__main__ import main


def report_data(path):
    html = path.read_text(encoding="utf-8")
    assert "<script src=" not in html and "<link " not in html
    assert "var uPlot=" in html and "Leon Sorokin" in html
    payload = html.split('<script type="application/json" id="results">')[1].split(
        "</script>"
    )[0]
    return json.loads(payload)


def test_cli_html_and_gui(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gui.logger, "handlers", [])
    monkeypatch.setattr(gui.logger, "level", gui.logger.level)
    report = tmp_path / "scores #1.html"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "ffmpeg-quality-metrics",
            "tests/dist-854x480.mkv",
            "tests/ref-1280x720.mkv",
            "--gui",
            "--html",
            str(report),
            "--gui-port",
            "8051",
            "--no-summary",
        ],
    )
    with patch.object(gui.webbrowser, "open") as launch:
        main()
    launch.assert_called_once_with(report.as_uri())
    output = capsys.readouterr()
    assert "deprecated" in output.err
    metrics = json.loads(output.out)
    data = report_data(report)
    assert data["framerate"] == 25
    assert data["clips"][0]["stats"] == metrics["global"]
    assert data["clips"][0]["metrics"]["psnr"]["n"] == [1, 2, 3]


def test_html_alongside_csv(tmp_path):
    report = tmp_path / "scores.html"
    output = tmp_path / "scores.csv"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "ffmpeg_quality_metrics",
            "tests/dist-854x480.mkv",
            "tests/ref-1280x720.mkv",
            "--html",
            str(report),
            "-of",
            "csv",
            "-o",
            str(output),
            "--no-summary",
        ],
        check=True,
    )
    assert report_data(report)["clips"] == [gui.load_clip(output)]


def test_standalone_comparison(tmp_path):
    csv = tmp_path / "scores.csv"
    csv.write_text(
        "n,psnr_avg,vmaf,integer_motion,scale_0,msad_avg,input_file_dist\n"
        "1,20,80,2,0.5,0.1,C:\\videos\\a.mp4\n"
        "2,30,,,0.6,0.2,C:\\videos\\a.mp4\n"
        "3,40,90,4,0.7,0.3,C:\\videos\\a.mp4\n",
        encoding="utf-8",
    )
    report = tmp_path / "compare.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ffmpeg_quality_metrics.gui_main",
            str(csv),
            "tests/example.json",
            "--framerate",
            "29.97",
            "--html",
            str(report),
            "--host",
            "localhost",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert not result.stdout
    assert "deprecated" in result.stderr
    data = report_data(report)
    assert data["framerate"] == 29.97
    a, b = data["clips"]
    assert a["name"] == "a.mp4"
    assert a["metrics"]["vmaf"]["n"] == [1, 3]
    assert a["metrics"]["vmaf"]["integer_motion"] == [2, 4]
    assert a["stats"]["vmaf"]["vmaf"]["average"] == 85
    assert a["stats"]["vif"]["scale_0"]["average"] == 0.6
    assert a["stats"]["msad"]["msad_avg"]["average"] == 0.2
    assert b["stats"]["vmaf"]["vmaf"]["average"] == 14.258


def test_temporary_report(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(gui.tempfile, "tempdir", str(tmp_path))
    clip = gui.load_clip(Path("tests/example.json"))
    with patch.object(gui.webbrowser, "open", return_value=False) as launch:
        report = gui.write_report([clip], None, None, open_browser=True)
    launch.assert_called_once_with(report.as_uri())
    assert str(report) in caplog.text
    assert report_data(report)["clips"] == [clip]


def test_embedded_data(tmp_path):
    key = "</script><script>alert(1)</script>"
    clip = gui.make_clip(
        "a.mp4",
        {
            "psnr": [
                {"n": 1, "psnr_avg": float("inf"), key: float("nan")},
                {"n": 2, "psnr_avg": 44},
            ]
        },
    )
    path = gui.write_report([clip], None, tmp_path / "report.html", open_browser=False)
    assert key not in path.read_text(encoding="utf-8")
    result = report_data(path)["clips"][0]
    assert result["metrics"]["psnr"]["psnr_avg"] == ["inf", 44]
    assert result["metrics"]["psnr"][key] == ["nan", None]
    assert result["stats"]["psnr"]["psnr_avg"]["average"] == 44


@pytest.mark.parametrize(
    "filename,contents", [("empty.csv", ""), ("empty.json", "{}"), ("unknown.txt", "")]
)
def test_bad_input(tmp_path, filename, contents):
    path = tmp_path / filename
    path.write_text(contents, encoding="utf-8")
    with pytest.raises(ValueError):
        gui.load_clip(path)


def test_standalone_html_protects_saved_results(tmp_path):
    original = Path("tests/example.json").read_bytes()
    scores = tmp_path / "scores.json"
    scores.write_bytes(original)
    report = tmp_path / "report.html"
    report.hardlink_to(scores)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ffmpeg_quality_metrics.gui_main",
            scores,
            "--html",
            report,
        ],
        capture_output=True,
        text=True,
    )
    assert scores.read_bytes() == original
    assert result.returncode == 2
    assert "--html must differ from the input files" in result.stderr


def test_html_framerate_override_is_not_applied_when_seeking(tmp_path):
    report = tmp_path / "seek.html"
    # Keep the reference, distorted and requested rates distinct.
    dist = tmp_path / "dist.mkv"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=128x72:rate=30:duration=1",
            "-c:v",
            "ffv1",
            str(dist),
        ],
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            "-m",
            "ffmpeg_quality_metrics",
            str(dist),
            "tests/ref-1280x720.mkv",
            "--start-offset",
            "0.04",
            "--framerate",
            "50",
            "--html",
            str(report),
            "--no-summary",
        ],
        check=True,
        capture_output=True,
    )
    assert report_data(report)["framerate"] == 30
