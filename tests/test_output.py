import os
import shutil
import subprocess
import sys
import tempfile
import json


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


def _run_cli(*args):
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
        check=True,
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


def test_output_file_must_not_overwrite_input(tmp_path):
    dist = tmp_path / "dist.mkv"
    shutil.copyfile("tests/dist-854x480.mkv", dist)
    original = dist.read_bytes()

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ffmpeg_quality_metrics",
            str(dist),
            "tests/ref-1280x720.mkv",
            "-m",
            "psnr",
            "-o",
            str(dist),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "--output-file must differ from the input files" in result.stderr
    assert dist.read_bytes() == original
