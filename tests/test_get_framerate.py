#!/usr/bin/env python3

import os
import subprocess

import pytest

from ffmpeg_quality_metrics import FfmpegQualityMetrics as ffqm
from ffmpeg_quality_metrics.ffmpeg_quality_metrics import FfmpegQualityMetricsError

REF = os.path.join(os.path.dirname(__file__), "ref-1280x720.mkv")


class TestGetFramerate:
    def test_fractional_ntsc_rate_and_frame_offset(self, tmp_path):
        clip = tmp_path / "ntsc.mkv"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=32x32:rate=24000/1001",
                "-t",
                "0.2",
                "-c:v",
                "ffv1",
                str(clip),
            ],
            check=True,
        )
        rate = ffqm.get_framerate(str(clip))
        assert rate == pytest.approx(24000 / 1001, abs=1e-9)
        f = ffqm(str(clip), str(clip), start_offset="f:100000", dry_run=True)
        offset = f._parse_start_offset(rate)
        assert offset is not None
        assert float(offset) == pytest.approx(100000 * 1001 / 24000, abs=1e-6)

    def test_integer_rate(self):
        # A normal file still reports its nominal 25 fps.
        fps = ffqm.get_framerate(REF)
        assert fps == pytest.approx(25, abs=0.01)

    def test_ffprobe_rate_when_banner_has_no_fps(self, monkeypatch):
        # Some container/codec combinations (e.g. FFV1 in .nut) make ffmpeg
        # print only "tbr"/"tbn" and no "<n> fps" token, so the banner regex
        # finds nothing. get_framerate must then fall back to ffprobe rather
        # than raising. We simulate the banner by stubbing run_command:
        #   - the ffmpeg -i call returns a banner without an fps token
        #   - the ffprobe call returns the exact rational rate
        import ffmpeg_quality_metrics.ffmpeg_quality_metrics as mod

        def fake_run_command(cmd, dry_run=False, allow_error=False):
            exe = os.path.basename(cmd[0])
            if exe.startswith("ffprobe"):
                # r_frame_rate query -> exact NTSC rational
                return ("30000/1001\n", "")
            # ffmpeg -i banner without an fps token (only tbr/tbn)
            return ("", "Stream #0:0: Video: ffv1, yuv420p, 320x240, 30 tbr, 240 tbn")

        monkeypatch.setattr(mod, "run_command", fake_run_command)

        fps = mod.FfmpegQualityMetrics.get_framerate("whatever.nut")
        assert fps == pytest.approx(30000 / 1001, abs=1e-6)

    def test_banner_fallback_when_ffprobe_is_unavailable(self, monkeypatch):
        import ffmpeg_quality_metrics.ffmpeg_quality_metrics as mod

        def fake_run_command(cmd, dry_run=False, allow_error=False):
            if os.path.basename(cmd[0]).startswith("ffprobe"):
                raise FileNotFoundError("ffprobe")
            return ("", "Stream #0:0: Video: h264, yuv420p, 320x240, 23.98 fps")

        monkeypatch.setattr(mod, "run_command", fake_run_command)
        assert mod.FfmpegQualityMetrics.get_framerate("video.mkv") == pytest.approx(
            23.98
        )

    def test_preserves_banner_when_probe_rates_differ(self, monkeypatch):
        import ffmpeg_quality_metrics.ffmpeg_quality_metrics as mod

        def fake_run_command(cmd, dry_run=False, allow_error=False):
            if "stream=avg_frame_rate" in cmd:
                return ("0/0", "")
            if "stream=r_frame_rate" in cmd:
                return ("60/1", "")
            return ("", "Stream #0:0: Video: h264, yuv420p, 320x240, 24 fps")

        monkeypatch.setattr(mod, "run_command", fake_run_command)
        assert mod.FfmpegQualityMetrics.get_framerate("video.mkv") == 24

    def test_prefers_matching_average_rate(self, monkeypatch):
        import ffmpeg_quality_metrics.ffmpeg_quality_metrics as mod

        def fake_run_command(cmd, dry_run=False, allow_error=False):
            if "stream=avg_frame_rate" in cmd:
                return ("24000/1001", "")
            if "stream=r_frame_rate" in cmd:
                return ("60/1", "")
            return ("", "Stream #0:0: Video: h264, yuv420p, 320x240, 23.98 fps")

        monkeypatch.setattr(mod, "run_command", fake_run_command)
        assert mod.FfmpegQualityMetrics.get_framerate("video.mkv") == pytest.approx(
            24000 / 1001
        )

    def test_raises_when_no_rate_anywhere(self, monkeypatch):
        # If neither the banner nor ffprobe yields a usable rate, the original
        # error is still raised.
        import ffmpeg_quality_metrics.ffmpeg_quality_metrics as mod

        def fake_run_command(cmd, dry_run=False, allow_error=False):
            exe = os.path.basename(cmd[0])
            if exe.startswith("ffprobe"):
                return ("0/0\n", "")  # unusable
            return ("", "Stream #0:0: Video: ffv1, yuv420p, 320x240, 30 tbr")

        monkeypatch.setattr(mod, "run_command", fake_run_command)

        with pytest.raises(FfmpegQualityMetricsError):
            mod.FfmpegQualityMetrics.get_framerate("whatever.nut")

    def test_ignores_fps_in_filename_and_metadata(self, tmp_path):
        clip = tmp_path / "clip 60 fps.mkv"
        os.symlink(os.path.abspath(REF), clip)
        fps = ffqm.get_framerate(str(clip))
        assert fps == pytest.approx(25, abs=0.01)

    def test_ignores_fps_in_metadata_banner(self, monkeypatch):
        import ffmpeg_quality_metrics.ffmpeg_quality_metrics as mod

        banner = (
            "Input #0, matroska,webm, from 'sample 60 fps.mkv':\n"
            "  Metadata:\n"
            "    title           : Recorded at 120 fps\n"
            "  Stream #0:0(eng): Video: h264, yuv420p, 1280x720, 29.97 fps, 29.97 tbr\n"
        )
        monkeypatch.setattr(mod, "run_command", lambda *a, **kw: ("", banner))
        fps = mod.FfmpegQualityMetrics.get_framerate("sample 60 fps.mkv")
        assert fps == pytest.approx(29.97, abs=0.001)
