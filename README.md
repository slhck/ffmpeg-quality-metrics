<h1 align="center">FFmpeg Quality Metrics</h1>

<p align="center">
  <img src="src/ffmpeg_quality_metrics/viewer/icon.png" alt="FFmpeg Quality Metrics logo" width="160" height="160">
</p>

<!-- ALL-CONTRIBUTORS-BADGE:START - Do not remove or modify this section -->
[![All Contributors](https://img.shields.io/badge/all_contributors-12-orange.svg?style=flat-square)](#contributors-)
<!-- ALL-CONTRIBUTORS-BADGE:END -->

[![PyPI version](https://img.shields.io/pypi/v/ffmpeg-quality-metrics.svg)](https://pypi.org/project/ffmpeg-quality-metrics)
[![Docker Image Version](https://img.shields.io/docker/v/slhck/ffmpeg-quality-metrics?sort=semver&label=Docker%20image)](https://hub.docker.com/r/slhck/ffmpeg-quality-metrics)
[![Python package](https://github.com/slhck/ffmpeg-quality-metrics/actions/workflows/python-package.yml/badge.svg)](https://github.com/slhck/ffmpeg-quality-metrics/actions/workflows/python-package.yml)

Calculate various video quality metrics with FFmpeg.

Currently supports:

- ✅ PSNR
- ✅ SSIM
- ✅ VIF
- ✅ MSAD
- ✅ VMAF, including [CUDA acceleration](#cuda-accelerated-vmaf)

It will output:

- the per-frame metrics
- global statistics (min/max/average/standard deviation)
- a GUI, if you want to visualize the results interactively in a browser

Author: Werner Robitza <werner.robitza@gmail.com>

> [!NOTE]
>
> Previous versions installed a `ffmpeg_quality_metrics` executable. To harmonize it with other tools, now the executable is called `ffmpeg-quality-metrics`. Please ensure you remove the old executable (e.g. run `which ffmpeg_quality_metrics` and remove the file).

**Contents:**

- [Requirements](#requirements)
- [Usage](#usage)
  - [Metrics](#metrics)
  - [Extended Options](#extended-options)
- [Examples](#examples)
- [Running with Docker](#running-with-docker)
- [Output](#output)
  - [JSON Output](#json-output)
  - [CSV Output](#csv-output)
- [GUI Visualization](#gui-visualization)
- [API](#api)
- [Contributors](#contributors)
- [License](#license)

------

## Requirements

What you need:

- OS: Linux, macOS, Windows
- Python 3.10 or higher
- FFmpeg 7.1 or higher:
  - **Linux:** Download a build matching your platform from [here](https://github.com/BtbN/FFmpeg-Builds/releases/tag/latest).
  - **macOS:** Download the *snapshot* build from [here](https://evermeet.cx/ffmpeg/) or install via `brew install ffmpeg`.
  - **Windows:** Download an FFmpeg binary from [here](https://www.gyan.dev/ffmpeg/builds/). The `git essentials` build will suffice.

Put the `ffmpeg` executable in your `$PATH`, e.g. `/usr/local/bin/ffmpeg`.
If you have `ffprobe`, also put it next to it. It is used to check the inputs before the calculation (see [Input Checks](#input-checks)) and as a fallback for FPS detection.

If you want to calculate VMAF, your ffmpeg build should include `libvmaf`. You also need the VMAF model files, which we bundle with this package, or you can download them from the [VMAF GitHub](https://github.com/Netflix/vmaf/tree/master/model). Note that the new VMAF v1 models (see [Specifying VMAF Model](#specifying-vmaf-model)) require an ffmpeg build linked against libvmaf 3.2.1 or newer.

Using [uv](https://docs.astral.sh/uv/getting-started/installation/):

```bash
uvx ffmpeg-quality-metrics
```

Using [pipx](https://pipx.pypa.io/latest/installation/):

```bash
pipx install ffmpeg-quality-metrics
```

Or, using pip:

```bash
pip3 install --user ffmpeg-quality-metrics
```

## Usage

In the simplest case, if you have a distorted (encoded, maybe scaled) version and the reference:

```bash
ffmpeg-quality-metrics distorted.mp4 reference.y4m
```

The distorted file will be automatically scaled to the resolution of the reference, and the default metrics (PSNR, SSIM) will be computed.

If your distorted file is not in time sync with the reference, use
`--dist-delay` to trim the unmatched lead-in before comparison. A positive
value means the distorted file starts that many seconds later than the
reference, so the reference lead-in is trimmed. A negative value means the
distorted file starts earlier, so its lead-in is trimmed:

```bash
# distorted.mp4 begins with reference content from 12.5 seconds onward
ffmpeg-quality-metrics distorted.mp4 reference.mp4 \
  --metrics vmaf --dist-delay 12.5
```

The files are decoded and trimmed in the filtergraph; neither input is
re-encoded. Metrics stop at the end of the shorter aligned stream, so trailing
content from the longer file is not compared against a repeated final frame.

> [!NOTE]
> Raw YUV files cannot be read with this tool. We should all be using lossless containers like Y4M or FFV1. If you have a raw YUV file, you can use FFmpeg to convert it to a format that this tool can read. Adjust the options as needed.
>
> ```bash
> ffmpeg -framerate 24 -video_size 1920x1080 -pix_fmt yuv420p -i input.yuv output.y4m
> ```

### Input Checks

Before calculating the metrics, the tool probes both inputs with `ffprobe` and compares their resolution, frame rate, and duration (or frame count). If they differ, it prints a warning that explains the consequence, for example:

```
WARNING - Resolutions differ: distorted 854x480, reference 1280x720. The distorted video will be scaled to 1280x720 (bicubic) before comparison, which affects the metric values.
WARNING - Durations differ: distorted 3.000 s, reference 2.000 s. Only the first 2.000 s are compared; the rest of the distorted video is ignored.
```

The tool stops with an error if an input cannot be read or has no video stream. `ffprobe` is expected next to the `ffmpeg` executable (see `--ffmpeg-path`) or in your `PATH`. If it is not found, the checks are skipped.

### Metrics

The following metrics are available in this tool:

| Metric | Description                                                                              | Scale                                                  | Components/Submetrics                                                                                                                                                                                                                                                        | Calculated by default? |
| ------ | ---------------------------------------------------------------------------------------- | ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- |
| PSNR   | [Peak Signal to Noise Ratio](https://en.wikipedia.org/wiki/Peak_signal-to-noise_ratio)   | dB (higher is better)                                  | `mse_avg`<br> `mse_y`<br> `mse_u`<br> `mse_v`<br> `psnr_avg`<br> `psnr_y`<br> `psnr_u`<br> `psnr_v`                                                                                                                                                                          | ✔️                     |
| SSIM   | [Structural Similarity](https://en.wikipedia.org/wiki/Structural_similarity)             | 0-100 (higher is better)                               | `ssim_y`<br> `ssim_u`<br> `ssim_v`<br> `ssim_avg`                                                                                                                                                                                                                            | ✔️                     |
| VMAF   | [Video Multi-Method Assessment Fusion](https://github.com/Netflix/vmaf)                  | 0-100 (higher is better)                               | `vmaf`<br> `integer_adm2`<br> `integer_adm_scale0`<br> `integer_adm_scale1`<br> `integer_adm_scale2`<br> `integer_adm_scale3`<br> `integer_motion2`<br> `integer_motion`<br> `integer_vif_scale0`<br> `integer_vif_scale1`<br> `integer_vif_scale2`<br> `integer_vif_scale3` | No                     |
| VIF    | [Visual Information Fidelity](https://en.wikipedia.org/wiki/Visual_information_fidelity) | 0-100 (higher is better)                               | `scale_0`<br> `scale_1`<br> `scale_2`<br> `scale_3`                                                                                                                                                                                                                          | No                     |
| MSAD   | Mean Sum of Absolute Differences                                                         | depends on input video, minimum is 0 (higher is worse) | `msad_y`<br> `msad_u`<br> `msad_v`<br> `msad_avg`                                                                                                                                                                                                                            | No                     |

As shown in the table, every metric can have more than one submetric computed, and they will be printed in the output. The exact set of VMAF submetrics depends on the chosen model and the libvmaf version; the table above shows the output for the default (v0) model. VMAF v1 models output different submetrics (e.g. CAMBI and chroma-related features).

If you want to calculate additional metrics, enable them with the `--metrics` option:

```
ffmpeg-quality-metrics distorted.mp4 reference.avi --metrics psnr ssim vmaf
```

Specify multiple metrics by separating them with a space (e.g., in the above example, `psnr ssim vmaf`).

Here, VMAF uses the default model. You can specify a different model with the [`--vmaf-model` option](#specifying-vmaf-model). VMAF also allows you to calculate even [more additional features](https://github.com/Netflix/vmaf/blob/master/resource/doc/features.md) as submetrics. You can enable these with the [`--vmaf-features` option](#specifying-vmaf-model-params).

### Extended Options

You can configure additional options related to scaling, speed etc.

See `ffmpeg-quality-metrics -h`:

```
usage: ffmpeg-quality-metrics [-h] [-n] [-v] [-p] [-k] [--tmp-dir TMP_DIR]
                              [-m {vmaf,psnr,ssim,vif,msad} [{vmaf,psnr,ssim,vif,msad} ...]]
                              [-s {fast_bilinear,bilinear,bicubic,experimental,neighbor,area,bicublin,gauss,sinc,lanczos,spline}]
                              [-r FRAMERATE] [--dist-delay DIST_DELAY] [-t THREADS]
                              [--num-frames NUM_FRAMES] [--start-offset START_OFFSET]
                              [--ffmpeg-path FFMPEG_PATH] [-o OUTPUT_FILE] [-of {json,csv}]
                              [--no-summary] [--gui] [--html HTML]
                              [--vmaf-model-path VMAF_MODEL_PATH]
                              [--vmaf-model-params VMAF_MODEL_PARAMS [VMAF_MODEL_PARAMS ...]]
                              [--vmaf-threads VMAF_THREADS] [--vmaf-subsample VMAF_SUBSAMPLE]
                              [--vmaf-10bit] [--vmaf-cuda]
                              [--vmaf-features VMAF_FEATURES [VMAF_FEATURES ...]]
                              dist ref

ffmpeg-quality-metrics v3.11.4

positional arguments:
  dist                                  input file, distorted
  ref                                   input file, reference

options:
  -h, --help                            show this help message and exit

General options:
  -n, --dry-run                         Do not run commands, just show what would be done (default:
                                        False)
  -v, --verbose                         Show verbose output (default: False)
  -p, --progress                        Show a progress bar (default: False)
  -k, --keep-tmp                        Keep temporary files for debugging purposes (default: False)
  --tmp-dir TMP_DIR                     Directory to store temporary files in (will use system
                                        default if not specified) (default: None)

Metric options:
  -m, --metrics {vmaf,psnr,ssim,vif,msad} [{vmaf,psnr,ssim,vif,msad} ...]
                                        Metrics to calculate. Specify multiple metrics like '--
                                        metrics ssim vmaf' (default: ['psnr', 'ssim'])

FFmpeg options:
  -s, --scaling-algorithm {fast_bilinear,bilinear,bicubic,experimental,neighbor,area,bicublin,gauss,sinc,lanczos,spline}
                                        Scaling algorithm for ffmpeg (default: bicubic)
  -r, --framerate FRAMERATE             Force an input framerate (default: None)
  --dist-delay DIST_DELAY               Temporally align the inputs by trimming unmatched leading
                                        frames. Positive trims the reference; negative trims the
                                        distorted input. (default: 0.0)
  -t, --threads THREADS                 Number of threads to do the calculations (default: 0)
  --num-frames NUM_FRAMES               Number of frames to analyze from the input files (default:
                                        all frames) (default: None)
  --start-offset START_OFFSET           Seek to this position before analyzing. Accepts timestamp
                                        (e.g., '00:00:10' or '10.5') or frame number with 'f:'
                                        prefix (e.g., 'f:100'). Note: seeking may not be frame-
                                        accurate due to keyframe constraints. (default: None)
  --ffmpeg-path FFMPEG_PATH             Path to ffmpeg executable (default: ffmpeg)

Output options:
  -o, --output-file OUTPUT_FILE         Output file for the metrics. If not specified, stdout will
                                        be used. (default: None)
  -of, --output-format {json,csv}       Output format for the metrics (default: json)
  --no-summary                          Do not print a summary of the global stats to stderr after
                                        the calculation (default: False)
  --gui                                 Open an interactive HTML report in the default browser
                                        (default: False)
  --html HTML                           Save a self-contained HTML report alongside JSON or CSV
                                        output (default: None)

VMAF options:
  --vmaf-model-path VMAF_MODEL_PATH     Use a specific VMAF model file. If none is chosen, picks a
                                        default model. You can also specify one of the following
                                        built-in models: ['vmaf_4k_v0.6.1.json', 'vmaf_v0.6.1.json',
                                        'vmaf_v0.6.1neg.json', 'vmaf_v1.0.16_1d5h_2160.json',
                                        'vmaf_v1.0.16_3d0h.json', 'vmaf_v1.0.16_3d0h_2160.json',
                                        'vmaf_v1.0.16_5d0h.json', 'vmaf_v1.0.16_hfr_1d5h_2160.json',
                                        'vmaf_v1.0.16_hfr_3d0h.json',
                                        'vmaf_v1.0.16_hfr_3d0h_2160.json',
                                        'vmaf_v1.0.16_hfr_5d0h.json'] (default: /opt/homebrew/opt/li
                                        bvmaf/share/libvmaf/model/vmaf_v0.6.1.json)
  --vmaf-model-params VMAF_MODEL_PARAMS [VMAF_MODEL_PARAMS ...]
                                        A list of params to pass to the VMAF model, specified as
                                        key=value. Specify multiple params like '--vmaf-model-params
                                        enable_transform=true enable_conf_interval=true' (default:
                                        None)
  --vmaf-threads VMAF_THREADS           Set the value of libvmaf's n_threads option. This determines
                                        the number of threads that are used for VMAF calculation.
                                        Set to 0 for auto. (default: 0)
  --vmaf-subsample VMAF_SUBSAMPLE       Set the value of libvmaf's n_subsample option. This is the
                                        subsampling interval, so set to 1 for default behavior.
                                        (default: 1)
  --vmaf-10bit                          Convert both inputs to 10 bit before calculating VMAF. This
                                        is recommended for VMAF v1 models (vmaf_v1.0.16 and newer),
                                        which should ideally be applied at 10-bit precision for SDR
                                        content. (default: False)
  --vmaf-cuda                           Compute VMAF on the GPU with CUDA decoding. Requires FFmpeg
                                        with libvmaf_cuda and scale_cuda, and VMAF as the sole metric.
  --vmaf-features VMAF_FEATURES [VMAF_FEATURES ...]
                                        A list of feature to enable. Pass the names of the features
                                        and any optional params. See https://github.com/Netflix/vmaf
                                        /blob/master/resource/doc/features.md for a list of
                                        available features. Params must be specified as 'key=value'.
                                        Multiple params must be separated by ':'. Specify multiple
                                        features like '--vmaf-features cambi:full_ref=true ciede'
                                        (default: None)
```


#### Seeking and Frame Selection

You can control which portion of the input videos to analyze using the `--start-offset` and `--num-frames` options.

To analyze only a specific number of frames (e.g., for faster processing or testing), use the `--num-frames` option:

```bash
ffmpeg-quality-metrics distorted.mp4 reference.y4m --num-frames 100
```

To skip the beginning of the video and start analysis at a specific position, use the `--start-offset` option. This accepts either a timestamp or a frame number:

```bash
# Seek to 10 seconds
ffmpeg-quality-metrics distorted.mp4 reference.y4m --start-offset 10

# Or use HH:MM:SS format
ffmpeg-quality-metrics distorted.mp4 reference.y4m --start-offset 00:00:10

# Seek to frame 100 (prefix with "f:")
ffmpeg-quality-metrics distorted.mp4 reference.y4m --start-offset f:100
```

> [!IMPORTANT]
> **Frame-rate override with seeking**: When `--start-offset` is used, the input `-r` override is omitted to avoid interfering with seeking. An explicit rate can still be used for `f:` offset conversion. Input frame-rate mismatch warnings and the report time axis use the actual source rates in that case.

> **Seeking Accuracy**: When using `--start-offset`, seeking may not be frame-accurate due to keyframe constraints in the video encoding. FFmpeg seeks to the nearest keyframe before the specified position and then decodes from there. For frame-accurate seeking, choose inputs that are all-I-frames like Y4M or FFV1.

### VMAF-specific Settings

As VMAF is more complex than the other metrics, it has a few more options.

#### Specifying VMAF Model

Use the `--vmaf-model-path` option to set the path to a different VMAF model file. The default is `vmaf_v0.6.1.json`.

This program has built-in support for the following models:

```
vmaf_v0.6.1.json
vmaf_v0.6.1neg.json
vmaf_4k_v0.6.1.json
vmaf_v1.0.16_3d0h.json
vmaf_v1.0.16_5d0h.json
vmaf_v1.0.16_1d5h_2160.json
vmaf_v1.0.16_3d0h_2160.json
vmaf_v1.0.16_hfr_3d0h.json
vmaf_v1.0.16_hfr_5d0h.json
vmaf_v1.0.16_hfr_1d5h_2160.json
vmaf_v1.0.16_hfr_3d0h_2160.json
```

The `vmaf_v0.6.1*` and `vmaf_4k_v0.6.1` files are the previous generation of models (VMAF v0). Use the `4k` version if you have a 4K reference sample. The `neg` version [is explained here](https://netflixtechblog.com/toward-a-better-quality-metric-for-the-video-community-7ed94e752a30).

The `vmaf_v1.0.16*` files are the new generation of models (VMAF v1), released in June 2026, which offer better accuracy than the v0 models. Pick the model based on your viewing scenario:

| Scenario       | Display | Normalized viewing distance | Model file                    | Score range |
| -------------- | ------- | --------------------------- | ----------------------------- | ----------- |
| Standard 1080p | 1080p   | 3H                          | `vmaf_v1.0.16_3d0h.json`      | [0, 100]    |
| Phone          | 1080p   | 5H                          | `vmaf_v1.0.16_5d0h.json`      | [0, 100]    |
| 4K default     | 2160p   | 1.5H                        | `vmaf_v1.0.16_1d5h_2160.json` | [0, 100]    |
| 4K consumer TV | 2160p   | 3H                          | `vmaf_v1.0.16_3d0h_2160.json` | [0, 110]    |

For high-frame-rate content (roughly 50/60 fps, e.g. sports), use the corresponding `vmaf_v1.0.16_hfr_*` variant instead.

> [!IMPORTANT]
> VMAF v1 models require an ffmpeg build linked against libvmaf 3.2.1 or newer. If your libvmaf is too old, this tool will print an error message. In that case, use the v0 models, or update your ffmpeg/libvmaf installation.
>
> Recent ffmpeg builds include a supported libvmaf version:
>
> - **Linux/Windows:** Download a release (or `master`) build from [BtbN's FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds/releases/tag/latest).
> - **macOS:** Run `brew upgrade ffmpeg libvmaf` to get libvmaf 3.2.1 or newer.
> - **Docker:** The [Docker image of this project](#running-with-docker) uses the latest ffmpeg release build from BtbN, which includes libvmaf 3.2.1 and supports the v1 models.

VMAF v1 should ideally be applied at 10-bit precision for SDR content, which helps more accurately capture the presence of banding. Use the `--vmaf-10bit` option to convert both inputs to 10 bit before calculating VMAF, even if they are 8-bit:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf --vmaf-model-path vmaf_v1.0.16_3d0h.json --vmaf-10bit
```

You can either specify an absolute path to an existing model, e.g.:

```
/usr/local/opt/libvmaf/share/model/vmaf_v0.6.1neg.json
```

Or pass the file name of a built-in model. So all of these work:

```bash
# use a built-in VMAF v0 model
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf --vmaf-model-path vmaf_v0.6.1neg.json

# use a built-in VMAF v1 model, measured at 10 bit as recommended
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf --vmaf-model-path vmaf_v1.0.16_3d0h.json --vmaf-10bit

# use a different path for models on your system
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf --vmaf-model-path /usr/local/opt/libvmaf/share/model/vmaf_v0.6.1neg.json
```

#### CUDA-Accelerated VMAF

Use `--vmaf-cuda` to decode both inputs with NVDEC and compute VMAF on the GPU.

```bash
ffmpeg-quality-metrics dist.mp4 ref.mp4 -m vmaf --vmaf-cuda
```

Use an NVIDIA GPU and an FFmpeg build with the `libvmaf_cuda` and `scale_cuda` filters and the `cuda` hardware accelerator. Check the build with `ffmpeg -filters` and `ffmpeg -hwaccels`. If you installed a separate CUDA-enabled build, select it with `--ffmpeg-path`. The prebuilt Docker image ships an FFmpeg build for CPU VMAF.

Use 8-bit inputs of the same resolution that the GPU can decode, and select VMAF as the sole metric with `-m vmaf`. Use CPU VMAF for `--vmaf-10bit`.

The decoded frames stay on the GPU. Use `--start-offset` to seek both inputs and `--dist-delay` to trim the unmatched lead-in. CUDA mode compares the overlapping frames and applies `--num-frames` after trimming. The VMAF submetrics in the output depend on the backend, model, and libvmaf version.

#### Specifying VMAF Features

VMAF includes several metrics, each of which correspond to a feature name. By default, only three core features are used. Use the `--vmaf-features` option to enable additional features on top of the core features.

The following table shows the available features:

| Metric    | Feature name    | Core feature in VMAF? |
| --------- | --------------- | --------------------- |
| PSNR      | `psnr`          |                       |
| PSNR-HVS  | `psnr_hvs`      |                       |
| CIEDE2000 | `ciede`         |                       |
| CAMBI     | `cambi`         |                       |
| VIF       | `vif`           | ✔️                     |
| ADM       | `adm`           | ✔️                     |
| Motion    | `motion`        | ✔️                     |
| SSIM      | `float_ssim`    |                       |
| MS-SSIM   | `float_ms_ssim` |                       |

To find out more about the features, check out the [VMAF documentation](https://github.com/Netflix/vmaf/blob/master/resource/doc/features.md).

For example, to enable the CAMBI feature, use:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf --vmaf-features cambi
```

To enable more than one feature, separate them with a space:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf --vmaf-features cambi psnr
```

#### VMAF Feature Parameters

Some features additionally take a number of optional parameters. The following table shows the available parameters for each feature:

| Feature   | Parameter                | Default  | Description                                                                                                                        |
| --------- | ------------------------ | -------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `adm`     | `adm_csf_mode`           | `0`      | Contrast sensitivity function                                                                                                      |
| `adm`     | `adm_enhn_gain_limit`    | `100.0`  | Enhancement gain imposed on adm, must be >= 1.0, where 1.0 means the gain is completely disabled                                   |
| `adm`     | `adm_norm_view_dist`     | `3.0`    | Normalized viewing distance = viewing distance / ref display's physical height                                                     |
| `adm`     | `adm_ref_display_height` | `1080`   | Reference display height in pixels                                                                                                 |
| `adm`     | `debug`                  | `false`  | Debug mode: enable additional output                                                                                               |
| `cambi`   | `enc_bitdepth`           |          | Encoding bitdepth.                                                                                                                 |
| `cambi`   | `enc_height`             |          | Encoding height.                                                                                                                   |
| `cambi`   | `enc_width`              |          | Encoding width.                                                                                                                    |
| `cambi`   | `eotf`                   | `bt1886` | Determines the EOTF used to compute the visibility thresholds.                                                                     |
| `cambi`   | `full_ref`               | `false`  | Set to `true` to enable full-reference CAMBI calculation.                                                                          |
| `cambi`   | `heatmaps_path`          |          | Set to a target folder where the CAMBI heatmaps will be stored as `.gray` files                                                    |
| `cambi`   | `max_log_contrast`       | `2`      | Maximum contrast in log luma level (2^max_log_contrast) at 10-bits.                                                                |
| `cambi`   | `src_height`             |          | Source height. Only used when full_ref=true.                                                                                       |
| `cambi`   | `src_width`              |          | Source width. Only used when full_ref=true.                                                                                        |
| `cambi`   | `topk`                   | `0.2`    | Ratio of pixels for the spatial pooling computation.                                                                               |
| `cambi`   | `tvi_threshold`          | `0.75`   | Visibility threshold for luminance ΔL < tvi_threshold*L_mean.                                                                      |
| `cambi`   | `window_size`            | `63`     | Window size to compute CAMBI: 63 corresponds to ~1 degree at 4k.                                                                   |
| `motion`  | `debug`                  | `true`   | Enable additional output for debugging.                                                                                            |
| `motion`  | `motion_force_zero`      | `false`  | Force the motion score to be zero. This parameter is a feature-specific parameter.                                                 |
| `ms_ssim` | `clip_db`                | `false`  | Clip dB scores                                                                                                                     |
| `ms_ssim` | `enable_db`              | `false`  | Write MS-SSIM values as dB                                                                                                         |
| `ms_ssim` | `enable_lcs`             | `false`  | Enable luminance, contrast and structure intermediate output                                                                       |
| `ssim`    | `clip_db`                | `false`  | Clip dB scores                                                                                                                     |
| `ssim`    | `enable_db`              | `false`  | Write SSIM values as dB                                                                                                            |
| `ssim`    | `enable_lcs`             | `false`  | Enable luminance, contrast and structure intermediate output                                                                       |
| `vif`     | `debug`                  | `false`  | Debug mode: enable additional output                                                                                               |
| `vif`     | `vif_enhn_gain_limit`    | `100.0`  | Enhancement gain imposed on vif, must be >= 1.0, where 1.0 means the gain is completely disabled                                   |
| `vif`     | `vif_kernelscale`        | `1.0`    | Scaling factor for the gaussian kernel (2.0 means multiplying the standard deviation by 2 and enlarge the kernel size accordingly) |

The parameters are specified as `key=value` pairs, separated by `:`. For example, to enable the full-reference CAMBI calculation, use:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf --vmaf-features cambi:full_ref=true
```

To generate the CAMBI heatmaps, use:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf --vmaf-features cambi:heatmaps_path=/tmp/cambi
```

#### VMAF Model Parameters

These parameters control the VMAF model itself (not the features).

| Parameter              | Description                                                                                                                                                                                                                                               | Default |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| `enable_transform`     | Enable the transform feature, which transforms the scores to represent quality as perceived on a phone ([used to be called `phone_model`](https://github.com/Netflix/vmaf/blob/master/resource/doc/models.md#predict-quality-on-a-cellular-phone-screen)) | `false` |
| `enable_conf_interval` | Enable the [confidence interval calculation](https://github.com/Netflix/vmaf/blob/master/resource/doc/conf_interval.md)                                                                                                                                   | `false` |

To specify these parameters, use the `--vmaf-model-params` option, and separate each parameter with a space. For example:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf --vmaf-model-params enable_transform=true enable_conf_interval=true
```

> [!NOTE]
>
> The `enable_conf_interval` parameter currently does not change the output.

You can also override individual feature options of the model by prefixing the option with the feature name and a dot. This is useful for the CAMBI feature used by VMAF v1 models: if you know the encode-side width, height, and bit depth of the distorted video (i.e., the dimensions and bit depth at which the video was actually encoded, before any rescaling for display), you can pass them along. For example, for a 1280x720 8-bit encoded video that is measured against a 1080p reference:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv -m vmaf \
    --vmaf-model-path vmaf_v1.0.16_3d0h.json --vmaf-10bit \
    --vmaf-model-params cambi.enc_width=1280 cambi.enc_height=720 cambi.enc_bitdepth=8
```

These overrides are merged into the model's CAMBI feature options. When they are not provided, CAMBI falls back to the input width/height and bit depth.

## Examples

Run PSNR, SSIM, VMAF and VIF at the same time:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv \
    -m psnr ssim vmaf vif
```

Run VMAF with all the features:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv \
    -m vmaf \
    --vmaf-features ciede cambi psnr psnr_hvs motion adm vif
```

Enable feature options for CAMBI full-reference calculation:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv \
    -m vmaf \
    --vmaf-features cambi:full_ref=true
```

## Running with Docker

You can use the pre-built image from Docker Hub:

```bash
docker run -v "$(pwd):/videos" -it slhck/ffmpeg-quality-metrics
```

Alternatively, download this repository and run

```bash
docker build -t ffmpeg-quality-metrics .
```

You can then run the container, which basically calls the Python script. To help you with mounting the volumes (since your videos are not stored in the container), you can run a helper script:

```bash
./docker_run.sh <dist> <ref> [OPTIONS]
```

Check the output of `./docker_run.sh` for more help.

For example, to run the tool with the bundled test videos and enable VMAF calculation:

```bash
./docker_run.sh test/dist-854x480.mkv test/ref-1280x720.mkv -m vmaf
```

## Output

This tool supports JSON or CSV output, including individual fields for planes/components/submetrics, and global statistics, as well as frame numbers (`n`).
By default, the output is written to stdout. If you want to write the output to a file, use the `-o`/`--output-file` option:

```bash
ffmpeg-quality-metrics dist.mkv ref.mkv -m psnr -o output.json
```

The output file will be in the same format as the JSON output.

After the calculation, a summary of the global stats (average, minimum, and maximum) of the main submetrics is printed to stderr, so it does not interfere with the JSON or CSV output on stdout:

```
INFO - Summary over 3 frames:
  metric         average        min        max
  vmaf            14.258     14.055     14.464
  psnr_avg        20.840     20.830     20.850
  ssim_avg         0.945      0.945      0.946
```

Use `--no-summary` to disable it.

### JSON Output

The JSON output will include a key for each metric, and the value will be a list of values for each frame. Each frame is a dictionary with individual metrics per frame.

For instance, PSNR and SSIM output averages as well as per-component metrics. VMAF outputs different metrics depending on the enabled features.

Non-finite frame values, such as PSNR for identical frames, are written as `null` in JSON.

The `global` key contains global statistics for each metric and its submetrics.

See the [`example.json`](test/example.json) file for an example of the output.

### CSV Output

CSV output is using the [tidy data](https://cran.r-project.org/web/packages/tidyr/vignettes/tidy-data.html) principle, using one column per feature and one line per frame (observation).

Example:

```csv
n,adm2,motion2,ms_ssim,psnr,ssim,vif_scale0,vif_scale1,vif_scale2,vif_scale3,vmaf,mse_avg,mse_u,mse_v,mse_y,psnr_avg,psnr_u,psnr_v,psnr_y,ssim_avg,ssim_u,ssim_v,ssim_y,input_file_dist,input_file_ref
1,0.70704,0.0,0.89698,18.58731,0.92415,0.53962,0.71805,0.75205,0.77367,15.44212,536.71,234.48,475.43,900.22,20.83,24.43,21.36,18.59,0.945,0.96,0.942,0.934,test/dist-854x480.mkv,test/ref-1280x720.mkv
2,0.7064,0.35975,0.89806,18.60299,0.9247,0.54025,0.71961,0.75369,0.77607,15.85038,535.29,239.4,469.49,896.98,20.84,24.34,21.41,18.6,0.946,0.96,0.943,0.934,test/dist-854x480.mkv,test/ref-1280x720.mkv
3,0.70505,0.35975,0.89879,18.6131,0.92466,0.5391,0.71869,0.75344,0.77616,15.63546,535.04,245.8,464.43,894.89,20.85,24.22,21.46,18.61,0.945,0.959,0.943,0.934,test/dist-854x480.mkv,test/ref-1280x720.mkv
```

As there is no tidy way to represent global data in the same CSV file, you can use other tools to aggregate the data.

## GUI Visualization

Use `--gui` to open an interactive report in your default browser after calculating metrics.

```bash
ffmpeg-quality-metrics dist.mp4 ref.mp4 --gui
```

The report shows the average scores for each clip above the per-frame charts. Drag across a chart to zoom in and double-click to reset. The other tabs show individual components, distributions, summary statistics and a sortable per-frame table. You can filter the table and export the matching rows as CSV.

<img alt="Average scores and per-frame charts for two encodes" src="gui.png" width="800" />

To save a report for later or share it, use `--html`. The HTML file includes the metrics and [uPlot](https://github.com/leeoniya/uPlot) charts. Anyone with a browser can open it offline without installing Python or FFmpeg or having access to the videos.

```bash
ffmpeg-quality-metrics dist.mp4 ref.mp4 -o results.json --html report.html
```

The JSON or CSV output still goes to stdout unless you specify `-o`. Combine `--gui` and `--html` to open the saved report. With `--gui` alone, the command writes the report to the system temporary directory and prints its path to stderr. You can delete the file when you're done.

To view existing JSON or CSV results, pass one or more files to `ffmpeg-quality-metrics-gui`. Supply `--framerate` to enable the time axis for saved results.

```bash
ffmpeg-quality-metrics-gui results.json
ffmpeg-quality-metrics-gui first.json second.csv --framerate 25
```

On a remote machine, use `--html` to save a comparison without opening a browser, then copy the file to your computer.

```bash
ffmpeg-quality-metrics-gui first.json second.csv --html comparison.html
```

The viewer runs without a web server or extra Python dependencies. The former `--gui-host`, `--gui-port`, `--host` and `--port` options are deprecated and ignored.

## API

The program exposes an API that you can use yourself:

```python
from ffmpeg_quality_metrics import FfmpegQualityMetrics

ffqm = FfmpegQualityMetrics("path/to/reference-video.mp4", "path/to/distorted-video.mp4")

# compare the inputs and log warnings if they differ (calculate() also runs this)
# returns (ref_info, dist_info), or None if ffprobe is not available
input_info = ffqm.check_inputs()

metrics = ffqm.calculate(["ssim", "psnr"])

# check the available metrics
print(metrics.keys())
# ['ssim', 'psnr']

# get the SSIM values for the first frame
print(metrics["ssim"][0])
# {'n': 1, 'ssim_y': 0.934, 'ssim_u': 0.96, 'ssim_v': 0.942, 'ssim_avg': 0.945}

# average the ssim_y values over all frames
print(sum([frame["ssim_y"] for frame in metrics["ssim"]]) / len(metrics["ssim"]))

# or just get the global stats
print(ffqm.get_global_stats()["ssim"]["ssim_y"]["average"])

# print a short summary table of the main submetrics
print(ffqm.get_summary())

# probe a single file
print(FfmpegQualityMetrics.probe_input("path/to/reference-video.mp4"))
# {'path': 'path/to/reference-video.mp4', 'width': 1280, 'height': 720, 'framerate': 25.0, 'duration': 10.0, 'nb_frames': 250}
```

For more usage please read [the docs](https://htmlpreview.github.io/?https://github.com/slhck/ffmpeg-quality-metrics/blob/master/docs/ffmpeg_quality_metrics.html).

## Contributors

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/OrkunKocyigit"><img src="https://avatars.githubusercontent.com/u/10797423?v=4&size=100" width="100px" height="100px" alt="Orkun Koçyiğit"/><br /><sub><b>Orkun Koçyiğit</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=OrkunKocyigit" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/CrypticSignal"><img src="https://avatars.githubusercontent.com/u/48166845?v=4&size=100" width="100px" height="100px" alt="Hamas Shafiq"/><br /><sub><b>Hamas Shafiq</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=CrypticSignal" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="http://codecalamity.com/"><img src="https://avatars.githubusercontent.com/u/3275435?v=4&size=100" width="100px" height="100px" alt="Chris Griffith"/><br /><sub><b>Chris Griffith</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=cdgriffith" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="http://codecalamity.com/"><img src="https://avatars.githubusercontent.com/u/17472224?v=4&size=100" width="100px" height="100px" alt="Ignacio Peletier"/><br /><sub><b>Ignacio Peletier</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=Sorkanius" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/nav9"><img src="https://avatars.githubusercontent.com/u/2093933?v=4&size=100" width="100px" height="100px" alt="Nav"/><br /><sub><b>Nav</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/issues?q=author%3Anav9" title="Bug reports">🐛</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/xt99"><img src="https://avatars.githubusercontent.com/u/608600?v=4&size=100" width="100px" height="100px" alt="Alexey Slobodiskiy"/><br /><sub><b>Alexey Slobodiskiy</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=xt99" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/ls-milkyway"><img src="https://avatars.githubusercontent.com/u/55090624?v=4&size=100" width="100px" height="100px" alt="ls-milkyway"/><br /><sub><b>ls-milkyway</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=ls-milkyway" title="Code">💻</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/antonkesy"><img src="https://avatars.githubusercontent.com/u/25124866?v=4&size=100" width="100px" height="100px" alt="Anton Kesy"/><br /><sub><b>Anton Kesy</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=antonkesy" title="Documentation">📖</a> <a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=antonkesy" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://roguekernel.com/"><img src="https://avatars.githubusercontent.com/u/263956334?v=4&size=100" width="100px" height="100px" alt="Rogue Kernel"/><br /><sub><b>Rogue Kernel</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=RogueKernel" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/davidlindero"><img src="https://avatars.githubusercontent.com/u/5320473?v=4&size=100" width="100px" height="100px" alt="David Lindero"/><br /><sub><b>David Lindero</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=davidlindero" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/vefose"><img src="https://avatars.githubusercontent.com/u/322361162?v=4&size=100" width="100px" height="100px" alt="vefose"/><br /><sub><b>vefose</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=vefose" title="Code">💻</a> <a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=vefose" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/42potatohead"><img src="https://avatars.githubusercontent.com/u/169598957?v=4&size=100" width="100px" height="100px" alt="Zaid Abu Baker"/><br /><sub><b>Zaid Abu Baker</b></sub></a><br /><a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=42potatohead" title="Code">💻</a> <a href="https://github.com/slhck/ffmpeg-quality-metrics/commits?author=42potatohead" title="Tests">⚠️</a></td>
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->

## License

ffmpeg-quality-metrics, Copyright (c) 2019-2025 Werner Robitza

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

For VMAF models, see `ffmpeg_quality_metrics/vmaf_models/LICENSE`.
