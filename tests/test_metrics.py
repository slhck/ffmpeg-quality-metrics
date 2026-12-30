#!/usr/bin/env python3

import csv
import json
import logging
import os
import shlex
import shutil
import subprocess
from io import StringIO
from typing import cast
from unittest.mock import patch

import pytest

from ffmpeg_quality_metrics import FfmpegQualityMetrics as ffqm
from ffmpeg_quality_metrics import VmafOptions
from ffmpeg_quality_metrics import ffmpeg_quality_metrics as metrics_module
from ffmpeg_quality_metrics.ffmpeg_quality_metrics import FfmpegQualityMetricsError

DIST = os.path.join(os.path.dirname(__file__), "dist-854x480.mkv")
REF = os.path.join(os.path.dirname(__file__), "ref-1280x720.mkv")

# generate with:
# python3 -m ffmpeg_quality_metrics test/dist-854x480.mkv test/ref-1280x720.mkv -m ssim psnr vmaf vif > test/response.json
with open(os.path.join(os.path.dirname(__file__), "response.json"), "r") as f:
    EXPECTED = json.load(f)
GLOBAL = EXPECTED["global"]

THRESHOLD = 0.25  # we need some threshold here because exact reproductions are not guaranteed across platforms


class TestMetrics:
    def test_all(self):
        run_ret_1 = ffqm(REF, DIST).calculate(metrics=["ssim"])
        run_ret_2 = ffqm(REF, DIST).calculate(metrics=["ssim", "psnr"])
        run_ret_3 = ffqm(REF, DIST).calculate(metrics=["ssim", "psnr", "vmaf"])

        assert len(run_ret_1) == 1
        assert len(run_ret_2) == 2
        assert len(run_ret_3) == 3

        for data in [run_ret_1, run_ret_2, run_ret_3]:
            for key, run_ret in data.items():
                self._test_frame_by_frame(EXPECTED[key], run_ret)

    def test_ssim(self):
        run_ret = ffqm(REF, DIST).calculate(["ssim"])["ssim"]
        self._test_frame_by_frame(EXPECTED["ssim"], run_ret)

    def test_psnr(self):
        run_ret = ffqm(REF, DIST).calculate(["psnr"])["psnr"]
        self._test_frame_by_frame(EXPECTED["psnr"], run_ret)

    def test_vmaf(self):
        vmaf_opts = {"model_path": "vmaf_v0.6.1.json"}
        run_ret = ffqm(REF, DIST).calculate(
            ["vmaf"], vmaf_options=cast(VmafOptions, vmaf_opts)
        )["vmaf"]
        self._test_frame_by_frame(EXPECTED["vmaf"], run_ret)

    @pytest.mark.parametrize("level", [logging.INFO, logging.DEBUG])
    def test_vmaf_log_only_formatted_for_debug(self, caplog, level):
        with (
            caplog.at_level(level, logger=metrics_module.logger.name),
            patch.object(metrics_module, "json", wraps=json) as log_json,
        ):
            frames = ffqm(REF, DIST).calculate(["vmaf"])["vmaf"]

        self._test_frame_by_frame(EXPECTED["vmaf"], frames)
        if level == logging.DEBUG:
            log_json.dumps.assert_called_once()
            assert "VMAF log:" in caplog.text
        else:
            log_json.dumps.assert_not_called()

    def test_vmaf_v1(self):
        vmaf_opts = {"model_path": "vmaf_v1.0.16_3d0h.json", "ten_bit": True}
        try:
            run_ret = ffqm(REF, DIST).calculate(
                ["vmaf"], vmaf_options=cast(VmafOptions, vmaf_opts)
            )["vmaf"]
        except FfmpegQualityMetricsError as e:
            if "libvmaf version" in str(e):
                pytest.skip("libvmaf version does not support VMAF v1 models")
            raise

        assert len(run_ret) == 3
        for frame in run_ret:
            assert 0 <= frame["vmaf"] <= 100
            # v1 models use CAMBI and speed_chroma features
            assert any(key.startswith("cambi") for key in frame.keys())
            assert any(key.startswith("speed_chroma") for key in frame.keys())

    def test_vmaf_10bit(self):
        vmaf_opts = {"model_path": "vmaf_v0.6.1.json", "ten_bit": True}
        run_ret = ffqm(REF, DIST).calculate(
            ["vmaf"], vmaf_options=cast(VmafOptions, vmaf_opts)
        )["vmaf"]

        # 8-to-10-bit conversion is lossless, so scores should be close to the 8-bit baseline
        for expected_frame, actual_frame in zip(EXPECTED["vmaf"], run_ret):
            assert abs(expected_frame["vmaf"] - actual_frame["vmaf"]) < 1.0

    def test_vmaf_features(self):
        vmaf_opts = {
            "features": [
                "cambi",
                "ciede",
                "vif",
                "adm",
                "motion",
                "float_ssim",
                "float_ms_ssim",
            ]
        }
        run_ret = ffqm(REF, DIST).calculate(
            ["vmaf"], vmaf_options=cast(VmafOptions, vmaf_opts)
        )["vmaf"]

        # the exact set of core feature keys depends on the libvmaf version,
        # so only check for the explicitly requested features
        for key in [
            "cambi",
            "ciede2000",
            "float_ssim",
            "float_ms_ssim",
            "integer_adm2",
            "integer_motion2",
            "integer_vif_scale0",
            "vmaf",
            "n",
        ]:
            assert key in run_ret[0]

    def test_vmaf_feature_options(self):
        vmaf_opts = {
            "features": [
                "cambi:full_ref=true",
            ]
        }
        run_ret = ffqm(REF, DIST).calculate(
            ["vmaf"], vmaf_options=cast(VmafOptions, vmaf_opts)
        )["vmaf"]

        for key in [
            "cambi",
            "cambi_source",
            "cambi_full_reference",
            "vmaf",
            "n",
        ]:
            assert key in run_ret[0]

    def test_vif(self):
        run_ret = ffqm(REF, DIST).calculate(["vif"])["vif"]
        self._test_frame_by_frame(EXPECTED["vif"], run_ret)

    def test_duplicate_metrics_deduplicated(self):
        data = ffqm(REF, DIST).calculate(["vif", "vif", "psnr", "psnr"])
        assert [fr["n"] for fr in data["vif"]] == [1, 2, 3]
        assert [fr["n"] for fr in data["psnr"]] == [1, 2, 3]
        self._test_frame_by_frame(EXPECTED["vif"], data["vif"])
        self._test_frame_by_frame(EXPECTED["psnr"], data["psnr"])

    def test_vif_and_msad(self):
        f = ffqm(REF, DIST)
        data = f.calculate(["vif", "msad"])

        assert [fr["n"] for fr in data["vif"]] == [1, 2, 3]
        assert [fr["n"] for fr in data["msad"]] == [1, 2, 3]
        for frame in data["vif"]:
            assert set(frame) == {"n", "scale_0", "scale_1", "scale_2", "scale_3"}
        for frame in data["msad"]:
            assert set(frame) == {"n", "msad_y", "msad_u", "msad_v", "msad_avg"}

        stats = f.get_global_stats()
        assert set(stats) == {"vif", "msad"}
        self._test_frame_by_frame(EXPECTED["vif"], data["vif"])

    def test_parse_interleaved_metadata_output(self):
        output = "\n".join(
            [
                "[Parsed_metadata_4 @ 0x1] frame:0    pts:0       pts_time:0",
                "[Parsed_metadata_4 @ 0x1] lavfi.vif.scale.0=0.25",
                "[Parsed_metadata_6 @ 0x2] frame:0    pts:0       pts_time:0",
                "[Parsed_metadata_6 @ 0x2] lavfi.msad.msad_avg=0.5",
                "[Parsed_metadata_4 @ 0x1] frame:1    pts:40      pts_time:0.04",
                "[Parsed_metadata_4 @ 0x1] lavfi.vif.scale.0=0.75",
                "[Parsed_metadata_6 @ 0x2] frame:1    pts:40      pts_time:0.04",
                "[Parsed_metadata_6 @ 0x2] lavfi.msad.msad_avg=1.5",
            ]
        )
        f = ffqm(REF, DIST)
        f._read_ffmpeg_output(output, ["vif", "msad"])

        assert f.data["vif"] == [{"n": 1, "scale_0": 0.25}, {"n": 2, "scale_0": 0.75}]
        assert f.data["msad"] == [
            {"n": 1, "msad_avg": 0.5},
            {"n": 2, "msad_avg": 1.5},
        ]

    def test_invalid_ffmpeg_path(self):
        with pytest.raises(FfmpegQualityMetricsError, match="Could not run ffmpeg"):
            ffqm(REF, DIST, ffmpeg_path="/nonexistent/ffmpeg")

    @pytest.mark.parametrize(
        "metric,column", [("vif", "scale_0"), ("msad", "msad_avg")]
    )
    def test_metadata_frame_numbers_match_other_metrics(self, metric, column):
        f = ffqm(REF, DIST)
        data = f.calculate(["psnr", metric])

        assert [fr["n"] for fr in data[metric]] == [fr["n"] for fr in data["psnr"]]

        # CSV rows must merge all metrics into the same frames, starting at 1
        rows = list(csv.DictReader(StringIO(f.get_results_csv())))
        assert [int(row["n"]) for row in rows] == [1, 2, 3]
        for row in rows:
            assert row["psnr_avg"] != ""
            assert row[column] != ""

    def _test_frame_by_frame(self, expected, run_ret):
        for expected_frame, actual_frame in zip(expected, run_ret):
            # only compare keys present in both, as the exact set of VMAF submetrics
            # depends on the libvmaf version
            common_keys = set(expected_frame.keys()) & set(actual_frame.keys())
            assert "n" in common_keys and len(common_keys) > 1
            for key in common_keys:
                assert abs(expected_frame[key] - actual_frame[key]) < THRESHOLD

    def test_global(self):
        f = ffqm(REF, DIST)
        f.calculate(metrics=["ssim", "psnr", "vmaf", "vif"])
        run_ret = f.get_global_stats()
        for key in GLOBAL.keys():
            for subkey in GLOBAL[key].keys():
                if subkey not in run_ret[key]:
                    # the exact set of VMAF submetrics depends on the libvmaf version
                    continue
                print(key, subkey)
                for metric in GLOBAL[key][subkey].keys():
                    assert (
                        abs(GLOBAL[key][subkey][metric] - run_ret[key][subkey][metric])
                        < THRESHOLD
                    )

    def test_summary(self):
        f = ffqm(REF, DIST)
        f.calculate(metrics=["psnr", "ssim", "vif"])
        summary = f.get_summary()
        lines = summary.splitlines()

        assert lines[0] == "Summary over 3 frames:"
        assert lines[1].split() == ["metric", "average", "min", "max"]

        rows = {line.split()[0]: line.split()[1:] for line in lines[2:]}
        # only the main submetrics are listed
        assert set(rows) == {
            "psnr_avg",
            "ssim_avg",
            "vif_scale_0",
            "vif_scale_1",
            "vif_scale_2",
            "vif_scale_3",
        }

        stats = f.get_global_stats()
        assert rows["psnr_avg"] == [
            f"{stats['psnr']['psnr_avg'][key]:.3f}" for key in ["average", "min", "max"]
        ]

    def test_summary_empty(self):
        assert ffqm(REF, DIST).get_summary() == ""

    def test_csv_output(self):
        f = ffqm(REF, DIST)
        f.calculate(metrics=["ssim", "psnr"])
        csv_output = f.get_results_csv()

        # Check that CSV output is not empty
        assert csv_output.strip() != ""

        # Otherwise lines end with "\r\r\n" when written to a file on Windows
        assert "\r" not in csv_output

        # Parse CSV properly using csv module
        csv_reader = csv.reader(StringIO(csv_output))
        rows = list(csv_reader)

        assert len(rows) > 0, "CSV should have at least a header row"
        headers = rows[0]

        # Verify expected columns exist
        expected_columns = [
            "n",
            "mse_avg",
            "mse_y",
            "mse_u",
            "mse_v",
            "psnr_avg",
            "psnr_y",
            "psnr_u",
            "psnr_v",
            "ssim_y",
            "ssim_u",
            "ssim_v",
            "ssim_avg",
            "input_file_dist",
            "input_file_ref",
        ]

        for col in expected_columns:
            assert col in headers, (
                f"Expected column '{col}' not found in CSV headers: {headers}"
            )

        # Check that we have data rows (at least 2 rows: header + data)
        assert len(rows) > 1, "CSV should contain header and at least one data row"

        # Verify data rows have correct number of columns
        for i, row in enumerate(rows[1:], 1):
            assert len(row) == len(headers), (
                f"Row {i} has {len(row)} values but expected {len(headers)}"
            )

            # Check that frame number (n) is numeric and starts from 1
            frame_num = int(row[headers.index("n")])
            assert frame_num == i, f"Frame number should be {i} but got {frame_num}"

            # Verify input file columns contain the correct file paths
            dist_col_idx = headers.index("input_file_dist")
            ref_col_idx = headers.index("input_file_ref")
            assert DIST in row[dist_col_idx], f"Expected distorted file path in row {i}"
            assert REF in row[ref_col_idx], f"Expected reference file path in row {i}"

    def test_num_frames(self):
        # Test with 2 frames (less than available)
        f = ffqm(REF, DIST, num_frames=2)
        f.calculate(metrics=["ssim", "psnr"])

        # Check that we only have 2 frames
        assert len(f.data["ssim"]) == 2
        assert len(f.data["psnr"]) == 2

        # Check that frame numbers are 1-2
        for i, frame in enumerate(f.data["ssim"], 1):
            assert frame["n"] == i

        # Test with 1 frame
        f = ffqm(REF, DIST, num_frames=1)
        f.calculate(metrics=["psnr"])

        assert len(f.data["psnr"]) == 1
        assert f.data["psnr"][0]["n"] == 1

        # Test with more frames than available (should return all available frames)
        f = ffqm(REF, DIST, num_frames=10)
        f.calculate(metrics=["psnr"])

        # Test videos have 3 frames, so even when asking for 10, we get 3
        assert len(f.data["psnr"]) == 3

        # Check that all frames are processed when num_frames is not specified
        f = ffqm(REF, DIST)
        f.calculate(metrics=["psnr"])

        # The test videos have 3 frames
        assert len(f.data["psnr"]) == 3

    def test_start_offset_timestamp(self):
        # Test with timestamp-based seeking (seek to 0.04s, which is frame 2 at 25fps)
        f = ffqm(REF, DIST, start_offset="0.04")
        f.calculate(metrics=["psnr"])

        # Should get 2 frames (frames 2 and 3)
        assert len(f.data["psnr"]) == 2

        # Frame numbers in output should still be sequential starting from 1
        # (ffmpeg resets frame numbering after seeking)
        for i, frame in enumerate(f.data["psnr"], 1):
            assert frame["n"] == i

    @pytest.mark.parametrize("progress", [False, True])
    def test_dry_run(self, capsys, progress):
        ret = ffqm(REF, DIST, dry_run=True, progress=progress).calculate(
            metrics=["ssim", "psnr"]
        )

        assert ret == {}
        out = capsys.readouterr().out
        assert out.startswith("ffmpeg ")
        assert "-filter_complex" in out

    def test_start_offset_frame(self):
        # Test with frame-based seeking (seek to frame 1, which is 0.04s at 25fps)
        f = ffqm(REF, DIST, start_offset="f:1")
        f.calculate(metrics=["psnr"])

        # Should get 2 frames (frames 2 and 3 from original)
        assert len(f.data["psnr"]) == 2

    @pytest.mark.parametrize("offset", ["f:-1", "f:nan", "f:inf", "f:-inf"])
    def test_start_offset_invalid_frame_values(self, offset):
        f = ffqm(REF, DIST, start_offset=offset, framerate=25)
        with pytest.raises(FfmpegQualityMetricsError, match="Invalid frame number"):
            f.calculate(["psnr"])

    @pytest.mark.parametrize("rate", [0, -1, float("nan"), float("inf"), float("-inf")])
    def test_start_offset_invalid_framerate(self, rate):
        f = ffqm(REF, DIST, start_offset="f:1", framerate=rate)
        with pytest.raises(FfmpegQualityMetricsError, match="Invalid framerate"):
            f.calculate(["psnr"])

    def test_start_offset_timestamp_overflow(self):
        f = ffqm(REF, DIST, start_offset="f:1e308", framerate=0.5)
        with pytest.raises(FfmpegQualityMetricsError, match="timestamp"):
            f.calculate(["psnr"])

    def test_pathlib_inputs_and_uppercase_yuv_rejection(self, tmp_path):
        from pathlib import Path

        f = ffqm(Path(REF), Path(DIST))
        assert f.ref == REF
        assert f.dist == DIST

        yuv_file = tmp_path / "clip.YUV"
        yuv_file.write_bytes(b"")
        with pytest.raises(
            FfmpegQualityMetricsError, match="YUV files are not supported"
        ):
            ffqm(yuv_file, Path(DIST))

    def test_start_offset_with_num_frames(self):
        # Test combining start_offset with num_frames
        f = ffqm(REF, DIST, start_offset="0.04", num_frames=1)
        f.calculate(metrics=["psnr"])

        # Should get only 1 frame
        assert len(f.data["psnr"]) == 1

    def test_repeated_calculate_does_not_accumulate(self):
        f = ffqm(REF, DIST)
        first = f.calculate(["psnr"])
        first_stats = f.get_global_stats()
        second = f.calculate(["psnr"])

        n_frames = len(EXPECTED["psnr"])
        assert len(second["psnr"]) == n_frames
        assert len(f.data["psnr"]) == n_frames
        assert [frame["n"] for frame in second["psnr"]] == list(range(1, n_frames + 1))
        assert f.get_global_stats() == first_stats

        # results returned by an earlier call stay intact
        assert len(first["psnr"]) == n_frames

    def test_repeated_calculate_keeps_other_metrics(self):
        # computing another metric on the same instance keeps earlier results
        f = ffqm(REF, DIST)
        f.calculate(["psnr"])
        ret = f.calculate(["ssim"])

        n_frames = len(EXPECTED["psnr"])
        assert set(ret) == {"psnr", "ssim"}
        assert len(ret["psnr"]) == n_frames
        assert len(ret["ssim"]) == n_frames
        assert set(f.get_global_stats()) == {"psnr", "ssim"}

    def test_dist_delay_aligns_streams(self, misaligned_clips):
        # The distorted clip is the reference content starting DELAY seconds in,
        # re-encoded at a lower bitrate. Without alignment the frames are paired
        # out of order and VMAF is low; with the correct dist_delay the streams
        # are aligned by trimming the reference's leading frames and VMAF is high.
        ref, dist, delay = misaligned_clips

        unaligned_vmaf = ffqm(ref, dist, framerate=30, dist_delay=0)
        unaligned_vmaf.calculate(metrics=["vmaf"])
        aligned_vmaf = ffqm(ref, dist, framerate=30, dist_delay=delay)
        aligned_vmaf.calculate(metrics=["vmaf"])

        unaligned_score = unaligned_vmaf.get_global_stats()["vmaf"]["vmaf"]["average"]
        aligned_score = aligned_vmaf.get_global_stats()["vmaf"]["vmaf"]["average"]

        # The aligned reference still contains one second more content than the
        # distorted clip. libvmaf must stop at the end of the shorter stream
        # rather than repeat the distorted clip's final frame against that tail.
        assert len(aligned_vmaf.data["vmaf"]) == 90

        # Alignment must raise VMAF substantially (regression guard: a broken
        # dist_delay leaves the score unchanged).
        assert aligned_score > unaligned_score + 20, (
            f"dist_delay did not align streams: unaligned={unaligned_score:.2f}, "
            f"aligned={aligned_score:.2f}"
        )

    def test_dist_delay_matches_manual_trim(self, misaligned_clips):
        # A positive dist_delay must produce the same result as physically
        # trimming the reference's leading frames by hand.
        ref, dist, delay = misaligned_clips

        via_param = ffqm(ref, dist, framerate=30, dist_delay=delay)
        via_param.calculate(metrics=["vmaf"])
        param_score = via_param.get_global_stats()["vmaf"]["vmaf"]["average"]

        trimmed_ref = os.path.join(os.path.dirname(dist), "ref_trimmed.mp4")
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                str(delay),
                "-i",
                ref,
                "-c:v",
                "libx264",
                "-qp",
                "0",
                "-pix_fmt",
                "yuv420p",
                trimmed_ref,
            ],
            check=True,
        )
        via_trim = ffqm(trimmed_ref, dist, framerate=30)
        via_trim.calculate(metrics=["vmaf"])
        trim_score = via_trim.get_global_stats()["vmaf"]["vmaf"]["average"]

        assert via_param.dist_delay == delay
        assert abs(param_score - trim_score) < 2.0, (
            f"dist_delay result {param_score:.2f} differs from manual trim "
            f"{trim_score:.2f}"
        )

    @pytest.mark.parametrize("metric", ["psnr", "ssim", "vif", "msad"])
    def test_dist_delay_bounds_non_vmaf_metrics(self, misaligned_clips, metric):
        ref, dist, delay = misaligned_clips

        aligned = ffqm(ref, dist, framerate=30, dist_delay=delay)
        aligned.calculate(metrics=[metric])

        assert len(aligned.data[metric]) == 90


@pytest.fixture(scope="module")
def misaligned_clips(tmp_path_factory):
    """
    Build a reference clip and a 'distorted' clip that emulates a capture which
    started `DELAY` seconds late: it is the reference content from `DELAY`
    onwards, re-encoded at a lower bitrate. Yields (ref_path, dist_path, delay).
    """
    delay = 2.0
    tmp = tmp_path_factory.mktemp("dist_delay")
    ref = os.path.join(tmp, "ref.mp4")
    dist = os.path.join(tmp, "dist.mp4")

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=1280x720:rate=30:duration=6",
            "-c:v",
            "libx264",
            "-qp",
            "10",
            "-pix_fmt",
            "yuv420p",
            ref,
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            str(delay),
            "-i",
            ref,
            "-t",
            "3",
            "-c:v",
            "libx264",
            "-b:v",
            "1500k",
            "-pix_fmt",
            "yuv420p",
            dist,
        ],
        check=True,
    )
    return ref, dist, delay


def test_special_characters_in_input_filenames(tmp_path):
    """Input filenames can contain FFmpeg filtergraph metacharacters."""
    timestamp = "12,30" if os.name == "nt" else "12:30"
    ref = tmp_path / f"ref_{timestamp}'s.mkv"
    dist = tmp_path / f"dist_{timestamp}'s.mkv"
    shutil.copy(REF, ref)
    shutil.copy(DIST, dist)

    ret = ffqm(str(ref), str(dist)).calculate(metrics=["ssim", "psnr"])
    assert len(ret["ssim"]) > 0
    assert len(ret["psnr"]) > 0


@pytest.mark.parametrize(
    "directory",
    [
        "O'Brien [review], draft;1",
        pytest.param(
            "colon:back\\slash",
            marks=pytest.mark.skipif(
                os.name == "nt", reason="POSIX-only path characters"
            ),
        ),
    ],
)
@pytest.mark.parametrize("metrics", [["ssim", "psnr"], ["vmaf"]])
def test_special_characters_in_temp_directory(tmp_path, directory, metrics):
    """Metric log files use the exact requested directory, including metacharacters."""
    target = tmp_path / directory
    f = ffqm(REF, DIST, tmp_dir=str(target), keep_tmp_files=True)
    if "vmaf" in metrics and "libvmaf" not in f.available_filters:
        pytest.skip("FFmpeg build does not have libvmaf")

    data = f.calculate(metrics=metrics)
    assert set(data) == set(metrics)
    for metric in metrics:
        assert [frame["n"] for frame in data[metric]] == [1, 2, 3]
        log_path = f.temp_files[f.METRIC_TO_FILTER_MAP[metric]]
        assert os.path.isfile(log_path)
        assert os.path.dirname(log_path) == str(target)
        assert os.path.getsize(log_path) > 0


def test_instances_use_distinct_temp_files():
    """Two instances on the same input basenames should not collide on temp log paths."""
    a = ffqm(REF, DIST)
    b = ffqm(REF, DIST)
    assert a.temp_files["ssim"] != b.temp_files["ssim"]
    assert a.temp_files["psnr"] != b.temp_files["psnr"]
    assert a.temp_files["libvmaf"] != b.temp_files["libvmaf"]


@pytest.mark.parametrize("delay_sign", [-1, 0, 1])
def test_cuda_aligns_inputs_before_vmaf(
    monkeypatch, capsys, misaligned_clips, delay_sign
):
    run_command = metrics_module.run_command

    def report_cuda_build(cmd, **kwargs):
        outputs = {
            "-filters": " .. libvmaf_cuda VV->V\n .. scale_cuda V->V\n",
            "-hwaccels": "Hardware acceleration methods:\ncuda\n",
        }
        if cmd[0] == "ffmpeg" and cmd[1] in outputs:
            return outputs[cmd[1]], ""
        return run_command(cmd, **kwargs)

    monkeypatch.setattr(metrics_module, "run_command", report_cuda_build)
    ref, dist, delay = misaligned_clips
    calculator = ffqm(
        ref,
        dist,
        dist_delay=delay * delay_sign,
        framerate=30,
        start_offset="0.5",
        num_frames=3,
        dry_run=True,
        vmaf_cuda=True,
    )
    assert calculator.calculate(["vmaf"]) == {}

    command = shlex.split(capsys.readouterr().out)
    for path in (ref, dist):
        index = command.index(path)
        assert command[index - 7 : index] == [
            "-ss",
            "0.5",
            "-hwaccel",
            "cuda",
            "-hwaccel_output_format",
            "cuda",
            "-i",
        ]
    filters = command[command.index("-filter_complex") + 1].split(";")
    ref_trim = f"trim=start={delay}," if delay_sign > 0 else ""
    dist_trim = f"trim=start={delay}," if delay_sign < 0 else ""
    assert filters[:4] == [
        f"[0:v]{ref_trim}trim=end_frame=3,settb=AVTB,setpts=PTS-STARTPTS[refaligned]",
        f"[1:v]{dist_trim}trim=end_frame=3,settb=AVTB,setpts=PTS-STARTPTS[distaligned]",
        "[refaligned]scale_cuda=format=yuv420p[refpts]",
        "[distaligned]scale_cuda=format=yuv420p[distpts]",
    ]
    assert filters[4].startswith("[distpts][refpts]libvmaf_cuda=")
    assert "shortest=1:repeatlast=0" in filters[4]


def test_default_vmaf_model_path_falls_back_when_share_dir_lacks_model(monkeypatch):
    share_dir = os.path.join("/usr", "local", "share", "model")
    share_model = os.path.join(share_dir, "vmaf_v0.6.1.json")
    bundled = os.path.join(ffqm.DEFAULT_VMAF_MODEL_DIRECTORY, "vmaf_v0.6.1.json")

    monkeypatch.setattr(metrics_module, "has_brew", lambda: False)
    monkeypatch.setattr(os.path, "isdir", lambda p: p == share_dir)
    monkeypatch.setattr(os.path, "isfile", lambda p: p == bundled)

    assert ffqm.get_default_vmaf_model_path() == bundled

    monkeypatch.setattr(os.path, "isfile", lambda p: p in {share_model, bundled})
    assert ffqm.get_default_vmaf_model_path() == share_model


def test_default_vmaf_model_path_falls_back_when_brew_dir_lacks_model(
    monkeypatch, tmp_path
):
    brew_model_dir = tmp_path / "brew_models"
    brew_model_dir.mkdir()
    share_model = os.path.join("/usr", "local", "share", "model", "vmaf_v0.6.1.json")
    bundled = os.path.join(ffqm.DEFAULT_VMAF_MODEL_DIRECTORY, "vmaf_v0.6.1.json")
    real_isfile = os.path.isfile

    monkeypatch.setattr(metrics_module, "has_brew", lambda: True)
    monkeypatch.setattr(metrics_module, "ffmpeg_is_from_brew", lambda: True)
    monkeypatch.setattr(
        ffqm, "get_brewed_vmaf_model_path", staticmethod(lambda: str(brew_model_dir))
    )
    monkeypatch.setattr(
        os.path, "isfile", lambda p: False if p == share_model else real_isfile(p)
    )

    assert ffqm.get_default_vmaf_model_path() == bundled

    brew_model = brew_model_dir / "vmaf_v0.6.1.json"
    brew_model.write_text("{}")
    assert ffqm.get_default_vmaf_model_path() == str(brew_model)


def test_probe_input_skips_nonfinite_or_negative_stream_duration(monkeypatch):
    payload = json.dumps(
        {
            "streams": [
                {
                    "width": 1280,
                    "height": 720,
                    "r_frame_rate": "25/1",
                    "duration": "nan",
                }
            ],
            "format": {"duration": "1.25"},
        }
    )
    monkeypatch.setattr(metrics_module, "run_command", lambda _cmd: (payload, ""))
    info = ffqm.probe_input(REF)
    assert info["duration"] == pytest.approx(1.25)

    payload_neg = json.dumps(
        {
            "streams": [{"width": 320, "height": 240, "duration": "-2.0"}],
            "format": {"duration": "inf"},
        }
    )
    monkeypatch.setattr(metrics_module, "run_command", lambda _cmd: (payload_neg, ""))
    assert ffqm.probe_input(REF)["duration"] is None


def test_read_psnr_and_ssim_temp_files_skip_blank_lines_and_extra_spaces(tmp_path):
    f = ffqm(REF, DIST, tmp_dir=str(tmp_path))
    with open(f.temp_files["psnr"], "w") as fp:
        fp.write(
            "\n  n:1  mse_avg:1.0   psnr_avg:48.131\n\n"
            "n:2 mse_avg:2.0 psnr_avg:45.120\n"
        )
    with open(f.temp_files["ssim"], "w") as fp:
        fp.write(
            "\n  n:1  Y:0.95  All:0.96 (13.979400)\n\nn:2 Y:0.94 All:0.95\t(13.010300)\n"
        )
    f._read_psnr_temp_file()
    f._read_ssim_temp_file()
    assert [row["n"] for row in f.data["psnr"]] == [1, 2]
    assert [row["n"] for row in f.data["ssim"]] == [1, 2]
    assert f.data["ssim"][0]["ssim_avg"] == pytest.approx(0.96)
