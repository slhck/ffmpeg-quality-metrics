"""Generate self-contained, offline quality reports."""

import base64
import csv
import json
import logging
import math
import tempfile
import webbrowser
from pathlib import Path
from string import Template
from typing import Any

from .ffmpeg_quality_metrics import FfmpegQualityMetrics, _summarize_values

logger = logging.getLogger("ffmpeg-quality-metrics")
VIEWER = Path(__file__).with_name("viewer")
PRIMARY = FfmpegQualityMetrics.SUMMARY_SUBMETRICS


def _csv_metric(key: str) -> str:
    if key.startswith(("mse_", "psnr_")):
        return "psnr"
    if key.startswith("scale_"):
        return "vif"
    if key.startswith("ssim_"):
        return "ssim"
    if key.startswith("msad_"):
        return "msad"
    # libvmaf can supply arbitrary additional feature names.
    return "vmaf"


def _read_csv(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or "n" not in reader.fieldnames:
            raise ValueError(f"{path} has no frame number column (n)")
        columns = {
            key: _csv_metric(key)
            for key in reader.fieldnames
            if key not in ("n", "input_file_dist", "input_file_ref")
        }
        for row in reader:
            data.setdefault("input_file_dist", row.get("input_file_dist"))
            frames: dict[str, dict[str, float]] = {}
            for key, metric in columns.items():
                if row[key]:
                    frames.setdefault(metric, {})[key] = float(row[key])
            for metric, frame in frames.items():
                frame["n"] = int(row["n"])
                data.setdefault(metric, []).append(frame)
    return data


def load_clip(path: Path) -> dict[str, Any]:
    """Read results without requiring the source videos or FFmpeg."""
    if path.suffix.lower() == ".json":
        with path.open(encoding="utf-8-sig") as stream:
            data = json.load(stream)
    elif path.suffix.lower() == ".csv":
        data = _read_csv(path)
    else:
        raise ValueError(f"Expected a JSON or CSV file, got {path}")

    return make_clip(data.get("input_file_dist") or path.stem, data, data.get("global"))


def make_clip(name: str, metrics: dict, stats: dict | None = None) -> dict[str, Any]:
    """Transpose each metric separately so subsampled series keep their frame numbers."""
    columns = {}
    summaries = {}
    for metric in PRIMARY:
        frames = metrics.get(metric)
        if not frames:
            continue
        series: dict[str, list] = {"n": [int(row["n"]) for row in frames]}
        summaries[metric] = {}
        saved = (stats or {}).get(metric, {})
        for key in dict.fromkeys(k for row in frames for k in row if k != "n"):
            values = [
                float(row[key]) if row.get(key) is not None else None for row in frames
            ]
            # JSON.parse rejects Infinity and NaN. Keep them visible in the table.
            series[key] = [
                str(v) if v is not None and not math.isfinite(v) else v for v in values
            ]
            if any(v is not None and math.isfinite(v) for v in values):
                summaries[metric][key] = saved.get(key) or _summarize_values(
                    [v for v in values if v is not None]
                )
        if len(series) > 1:
            columns[metric] = series

    if not columns:
        raise ValueError(f"No per-frame metrics found in {name}")
    return {
        "name": name.replace("\\", "/").split("/")[-1],
        "metrics": columns,
        "stats": summaries,
    }


def write_report(
    clips: list[dict[str, Any]],
    framerate: float | None,
    output: Path | None,
    *,
    open_browser: bool,
) -> Path:
    """Embed the assets and data in one file. Close it before launching on Windows."""
    if framerate is not None and (not math.isfinite(framerate) or framerate <= 0):
        raise ValueError("Frame rate must be a positive finite number")

    def read(asset: str) -> str:
        return (VIEWER / asset).read_text(encoding="utf-8")

    payload = json.dumps(
        {"clips": clips, "framerate": framerate, "primary": PRIMARY},
        allow_nan=False,
        separators=(",", ":"),
    )
    # An HTML parser recognizes </script> even in a JSON string.
    html = Template(read("index.html")).substitute(
        data=payload.replace("<", r"\u003c"),
        logo=base64.b64encode((VIEWER / "icon.png").read_bytes()).decode("ascii"),
        license=read("vendor/LICENSE"),
        uplot=read("vendor/uPlot.iife.min.js"),
        styles=read("vendor/uPlot.min.css") + "\n" + read("style.css"),
        viewer=read("viewer.js"),
    )
    if output is None:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", prefix="ffqm-", suffix=".html", delete=False
        ) as stream:
            stream.write(html)
            output = Path(stream.name)
    else:
        output.write_text(html, encoding="utf-8")

    logger.info("HTML report written to %s", output)
    if open_browser:
        try:
            opened = webbrowser.open(output.resolve().as_uri())
        except (webbrowser.Error, OSError):
            opened = False
        if not opened:
            logger.warning("Could not launch a browser. Open %s manually.", output)
    return output
