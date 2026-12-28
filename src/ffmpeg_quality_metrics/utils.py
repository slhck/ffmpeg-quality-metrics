# ffmpeg-quality-metrics
# Author: Werner Robitza
# License: MIT

import logging
import os
import shlex
import subprocess
from pathlib import Path
from platform import system
from shutil import which
from typing import List, Tuple

IS_WIN = system() in ["Windows", "cli"]

logger = logging.getLogger("ffmpeg-quality-metrics")


def same_file(first: str | Path, second: str | Path) -> bool:
    """Compare file identities, including hard links and case aliases."""
    try:
        return os.path.samefile(first, second)
    except FileNotFoundError:
        # Either output may not exist yet.
        return Path(first).resolve() == Path(second).resolve()


def win_path_check(path: str) -> str:
    """
    Format a file path correctly for Windows

    Args:
        path (str): The path to format

    Returns:
        str: The formatted path
    """
    if IS_WIN:
        return path.replace("\\", "/").replace(":", "\\:")
    return path


def win_vmaf_model_path_check(path: str) -> str:
    """
    Format vmaf model file path correctly for Windows

    Args:
        path (str): The path to format

    Returns:
        str: The formatted path
    """
    if IS_WIN:
        return win_path_check(path).replace("\\", "\\\\\\")
    return path


def escape_filter_path(path: str) -> str:
    """Escape a path for FFmpeg's filter-option parser (not the filtergraph)."""
    if IS_WIN:
        path = path.replace("\\", "/")
    return "".join(
        f"\\{char}" if char in "\\':" or char.isspace() else char for char in path
    )


def quote_filtergraph_arg(value: str) -> str:
    """Quote an option string for FFmpeg's filtergraph parser."""
    return "'" + value.replace("'", "'\\''") + "'"


def has_brew() -> bool:
    """
    Check if the user has Homebrew installed

    Returns:
        bool: True if Homebrew is installed, False otherwise
    """
    return which("brew") is not None


def ffmpeg_is_from_brew() -> bool:
    """
    Is the used ffmpeg from Homebrew?

    Returns:
        bool: True if ffmpeg is from Homebrew, False otherwise
    """
    ffmpeg_path = which("ffmpeg")
    if ffmpeg_path is None:
        return False

    return os.path.islink(ffmpeg_path) and "Cellar/ffmpeg" in os.readlink(ffmpeg_path)


def get_ffprobe_path(ffmpeg_path: str = "ffmpeg") -> str:
    """
    Return the path to ffprobe, located next to the given ffmpeg executable.

    Args:
        ffmpeg_path (str): Path to the ffmpeg executable

    Returns:
        str: Path to ffprobe, or "ffprobe" if ffmpeg_path has no directory
    """
    ffprobe_dir = os.path.dirname(ffmpeg_path)
    return os.path.join(ffprobe_dir, "ffprobe") if ffprobe_dir else "ffprobe"


def quoted_cmd(cmd: List[str]) -> str:
    """
    Quote a command for printing.

    Args:
        cmd (list): The command to quote

    Returns:
        str: The quoted command
    """
    return " ".join([shlex.quote(c) for c in cmd])


def run_command(
    cmd, dry_run: bool = False, allow_error: bool = False
) -> Tuple[str, str]:
    """
    Run a command directly
    """
    logger.debug(quoted_cmd(cmd))
    if dry_run:
        return "", ""

    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, stderr = process.communicate()

    if allow_error or process.returncode == 0:
        return stdout.decode("utf-8"), stderr.decode("utf-8")
    else:
        raise RuntimeError(
            f"error running command: {quoted_cmd(cmd)}\n{stdout.decode('utf-8')}\n{stderr.decode('utf-8')}"
        )
