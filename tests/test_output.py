import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest


def test_output_file():
    with tempfile.NamedTemporaryFile(
        mode="w+", delete=False, suffix=".json"
    ) as tmp_file:
        output_file = tmp_file.name

    try:
        subprocess.check_call(
            [
                "python3",
                "-m",
                "ffmpeg_quality_metrics",
                "tests/dist-854x480.mkv",
                "tests/ref-1280x720.mkv",
                "-m",
                "psnr",
                "-o",
                output_file,
            ]
        )

        with open(output_file, "r") as f:
            data = json.load(f)

        assert "psnr" in data
        assert "global" in data
        assert len(data["psnr"]) > 0

    finally:
        if os.path.exists(output_file):
            os.remove(output_file)


def test_csv_output_file(tmp_path):
    dist = tmp_path / "動画.mkv"
    shutil.copy("tests/dist-854x480.mkv", dist)
    output_file = tmp_path / "scores.csv"

    subprocess.check_call(
        [
            "python3",
            "-m",
            "ffmpeg_quality_metrics",
            str(dist),
            "tests/ref-1280x720.mkv",
            "-m",
            "psnr",
            "-of",
            "csv",
            "-o",
            str(output_file),
        ]
    )

    content = output_file.read_bytes()
    assert b"\r\r\n" not in content
    assert dist.name in content.decode("utf-8")


def _run_cli(*args, check=True):
    return subprocess.run(
        [
            "python3",
            "-m",
            "ffmpeg_quality_metrics",
            "tests/dist-854x480.mkv",
            "tests/ref-1280x720.mkv",
            "-m",
            "psnr",
            "ssim",
            *args,
        ],
        capture_output=True,
        text=True,
        check=check,
    )


def test_summary_on_stderr():
    result = _run_cli()

    # stdout contains only the JSON output
    data = json.loads(result.stdout)
    assert "psnr" in data

    assert "Summary over 3 frames" in result.stderr
    assert "psnr_avg" in result.stderr
    assert "ssim_avg" in result.stderr
    assert "Summary" not in result.stdout


def test_no_summary():
    result = _run_cli("--no-summary")

    assert "Summary" not in result.stderr
    json.loads(result.stdout)


def test_identical_videos_emit_strict_psnr_json():
    def reject_nonfinite(value):
        raise ValueError(f"Invalid JSON number: {value}")

    result = subprocess.run(
        [
            "python3",
            "-m",
            "ffmpeg_quality_metrics",
            "tests/ref-1280x720.mkv",
            "tests/ref-1280x720.mkv",
            "-m",
            "psnr",
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    data = json.loads(result.stdout, parse_constant=reject_nonfinite)
    assert data["psnr"]
    assert all(frame["psnr_avg"] is None for frame in data["psnr"])
    assert all(frame["mse_avg"] == 0.0 for frame in data["psnr"])


def test_invalid_ffmpeg_path():
    result = subprocess.run(
        [
            "python3",
            "-m",
            "ffmpeg_quality_metrics",
            "tests/dist-854x480.mkv",
            "tests/ref-1280x720.mkv",
            "--ffmpeg-path",
            "/nonexistent/ffmpeg",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    assert len(result.stderr.strip().splitlines()) == 1
    assert "Could not run ffmpeg at '/nonexistent/ffmpeg'" in result.stderr


@pytest.mark.parametrize("option", ["--output-file", "--html"])
@pytest.mark.parametrize("alias", ["direct", "relative", "symlink", "hardlink", "case"])
def test_protect_input_files(tmp_path, option, alias):
    dist = tmp_path / "dist.mkv"
    ref = tmp_path / "ref.mkv"
    original = Path("tests/dist-854x480.mkv").read_bytes()
    dist.write_bytes(original)
    ref.write_bytes(original)
    output = tmp_path / "results"
    if alias == "direct":
        output = dist
    elif alias == "relative":
        output = Path(os.path.relpath(ref))
    elif alias == "symlink":
        output.symlink_to(dist)
    elif alias == "hardlink":
        output.hardlink_to(ref)
    else:
        output = tmp_path / "DIST.mkv"
        if not output.exists():
            pytest.skip("Case-sensitive filesystem")

    result = subprocess.run(
        [sys.executable, "-m", "ffmpeg_quality_metrics", dist, ref, option, output],
        capture_output=True,
        text=True,
    )
    assert dist.read_bytes() == ref.read_bytes() == original
    assert result.returncode == 2
    assert f"{option} must differ from the input files" in result.stderr


@pytest.mark.parametrize("alias", ["direct", "hardlink", "case"])
def test_distinct_report_outputs(tmp_path, alias):
    scores = tmp_path / "scores.json"
    report = scores
    if alias == "hardlink":
        scores.write_text("original")
        report = tmp_path / "report.html"
        report.hardlink_to(scores)
    elif alias == "case":
        if not tmp_path.with_name(tmp_path.name.swapcase()).exists():
            pytest.skip("Case-sensitive filesystem")
        report = tmp_path / "SCORES.JSON"

    result = _run_cli("-o", scores, "--html", report, check=False)
    assert result.returncode == 2
    assert "--html must differ" in result.stderr
    if alias == "hardlink":
        assert scores.read_text() == "original"
    elif alias == "case" and scores.exists():
        assert "psnr" in json.loads(scores.read_text())
    else:
        assert not scores.exists()
