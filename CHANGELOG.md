## [3.15.6] - 2026-12-29

### 🐛 Bug Fixes

- *(offset)* Preserve fractional frame rates (#117)

### ⚙️ Miscellaneous Tasks

- *(release)* Bump version to 3.15.6
## [3.15.5] - 2026-12-28

### 🐛 Bug Fixes

- *(cli)* Prevent reports from overwriting inputs

### ⚙️ Miscellaneous Tasks

- *(release)* Bump version to 3.15.5
## [3.15.4] - 2026-12-27

### 🐛 Bug Fixes

- *(metrics)* Escape temporary paths in log filters (#109)

### 📚 Documentation

- *(contributors)* Credit 42potatohead for code and tests

### ⚙️ Miscellaneous Tasks

- *(ci)* Restrict workflow permissions and pin actions
- *(release)* Bump version to 3.15.4
## [3.15.3] - 2026-12-27

### 🐛 Bug Fixes

- *(metrics)* Skip invalid durations and blank log lines (#107)
- *(ssim)* Accept tabs before the dB value

### ⚙️ Miscellaneous Tasks

- Bump version to 3.15.3
## [3.15.2] - 2026-12-24

### 🐛 Bug Fixes

- *(deps)* Update filelock to patched version

### ⚙️ Miscellaneous Tasks

- Bump version to 3.15.2
## [3.15.1] - 2026-12-24

### 🐛 Bug Fixes

- *(docker)* Install the checked-out package
- Emit valid JSON for non-finite frame metric values (#106)
- Check converted path strings for YUV inputs (#105)

### ⚙️ Miscellaneous Tasks

- Bump version to 3.15.1
## [3.15.0] - 2026-12-22

### 🚀 Features

- *(gui)* Add offline HTML reports with uPlot

### ⚙️ Miscellaneous Tasks

- Bump version to 3.15.0
## [3.14.4] - 2026-12-22

### 🐛 Bug Fixes

- *(seek)* Reject invalid frame offsets (#104)
- *(seek)* Reject zero rates and timestamp overflow

### ⚙️ Miscellaneous Tasks

- Bump version to 3.14.4
## [3.14.3] - 2026-12-20

### 🐛 Bug Fixes

- *(gui)* Scope Click output redirection to the dashboard
- Deduplicate metric names in calculate() (#102)
- Match fps only on video stream lines in get_framerate() (#103)

### 📚 Documentation

- *(readme)* Center project icon artwork

### ⚙️ Miscellaneous Tasks

- Bump version to 3.14.3
## [3.14.2] - 2026-12-16

### ⚡ Performance

- Skip pretty-printing the full VMAF log outside debug mode

### ⚙️ Miscellaneous Tasks

- Bump version to 3.14.2
## [3.14.1] - 2026-12-16

### 🐛 Bug Fixes

- *(vmaf)* Fall back to the bundled model if missing

### 📚 Documentation

- *(contributors)* Credit vefose for code and tests

### ⚙️ Miscellaneous Tasks

- *(ci)* Publish releases to PyPI with OIDC
- Bump version to 3.14.1
## [3.14.0] - 2026-12-08

### 🚀 Features

- *(vmaf)* Add CUDA acceleration

### 📚 Documentation

- *(vmaf)* Document CUDA setup

### ⚙️ Miscellaneous Tasks

- Bump version to 3.14.0
## [3.13.1] - 2026-12-08

### 🐛 Bug Fixes

- *(ci)* Avoid workflow edits in FFmpeg updates
- *(metrics)* Sanitize temp log names (#98)

### ⚙️ Miscellaneous Tasks

- Bump version to 3.13.1
## [3.13.0] - 2026-10-14

### 🚀 Features

- *(cli)* Print global stats summary to stderr
- *(input)* Check inputs before calculation

### 🐛 Bug Fixes

- *(vif)* Keep VIF and MSAD metadata output apart
- *(cli)* Report an invalid ffmpeg path clearly

### 🚜 Refactor

- *(log)* Build level formatters once (#93)
- *(calculate)* Drop redundant re-raise (#94)

### ⚙️ Miscellaneous Tasks

- Update pre-commit config
- Bump version to 3.13.0
## [3.12.7] - 2026-10-11

### 🐛 Bug Fixes

- *(deps)* Update dependencies with known vulnerabilities

### ⚙️ Miscellaneous Tasks

- Require Python 3.10 and support Python 3.15
- Bump version to 3.12.7
## [3.12.6] - 2026-10-11

### 🐛 Bug Fixes

- Avoid mutable default arguments

### ⚙️ Miscellaneous Tasks

- Add workflow to auto-update ffmpeg
- Bump version to 3.12.6
## [3.12.5] - 2026-10-09

### 🐛 Bug Fixes

- Reset metric data on repeated calculate() calls

### ⚙️ Miscellaneous Tasks

- Bump version to 3.12.5
## [3.12.4] - 2026-10-09

### 🐛 Bug Fixes

- Print ffmpeg command in dry-run mode

### ⚙️ Miscellaneous Tasks

- Add code contribution for @antonkesy
- Bump version to 3.12.4
## [3.12.3] - 2026-10-08

### 🐛 Bug Fixes

- Align VIF/MSAD frame numbers with other metrics (#90)

### 📚 Documentation

- *(readme)* Add centered project icon

### 🧪 Testing

- Check VIF/MSAD frame numbers match PSNR

### ⚙️ Miscellaneous Tasks

- Bump version to 3.12.3
## [3.12.2] - 2026-09-17

### 🐛 Bug Fixes

- Fall back to ffprobe in get_framerate when banner has no fps token

### 📚 Documentation

- Add note on ffprobe

### ⚙️ Miscellaneous Tasks

- Add @davidlindero to contributors
- Bump version to 3.12.2
## [3.12.1] - 2026-07-29

### 🐛 Bug Fixes

- Apply dist_delay via trim filter so temporal alignment works
- Correct delayed alignment and bound metric overlap
- Bound all metrics to aligned overlap

### ⚙️ Miscellaneous Tasks

- Add contributor
- Bump version to 3.12.1
## [3.12.0] - 2026-07-10

### 🚀 Features

- Add support for vmaf 1.0

### ⚙️ Miscellaneous Tasks

- Bump version to 3.12.0
## [3.11.4] - 2026-05-12

### ⚙️ Miscellaneous Tasks

- Bump ffmpeg version
- Update pytest
- Bump version to 3.11.4
## [3.11.3] - 2026-03-30

### 🐛 Bug Fixes

- *(build)* Add missing LICENSE.md

### 📚 Documentation

- Fix syntax

### ⚙️ Miscellaneous Tasks

- Replace mypy with ty for type checking
- *(build)* Relax uv_build upper bound to <1.0.0
- Bump version to 3.11.3
## [3.11.2] - 2026-01-20

### 🐛 Bug Fixes

- Update dependencies to address security vulnerabilities

### ⚙️ Miscellaneous Tasks

- Bump version to 3.11.2
## [3.11.1] - 2026-01-20

### 🐛 Bug Fixes

- Drop Python 3.9 support to fix filelock vulnerability

### ⚙️ Miscellaneous Tasks

- Bump version to 3.11.1
## [3.11.0] - 2026-01-13

### 🚀 Features

- Add --ffmpeg-path option

### ⚙️ Miscellaneous Tasks

- Update support to python 3.15
- Test only Python 3.9 and 3.15
- Bump version to 3.11.0

### ◀️ Revert

- Use Python 3.14 instead of 3.15
## [3.10.0] - 2025-11-01

### 🚀 Features

- Add --start-offset and --num-frames options

### 🐛 Bug Fixes

- Resolve mypy type errors
- Configure mypy to ignore dash library type issues

### 📚 Documentation

- Add Visual Information Fidelity wiki link (#73)
- Add antonkesy as a contributor for doc (#74)

### 🧪 Testing

- Increase threshold to account for cross-platform differences

### ⚙️ Miscellaneous Tasks

- Remove gitchangelog files
- Bump version to 3.10.0
## [3.9.0] - 2025-10-22

### 🚀 Features

- Allow multi-clip comparison

### 🐛 Bug Fixes

- Type errors

### ⚙️ Miscellaneous Tasks

- Bump version to 3.9.0
## [3.8.0] - 2025-10-20

### 🚀 Features

- Add optional GUI

### 🧪 Testing

- Update tests for ffmpeg 8.0

### ⚙️ Miscellaneous Tasks

- Bump version to 3.8.0
## [3.7.2] - 2025-10-17

### ⚙️ Miscellaneous Tasks

- Add commitizen for conventional commits
- Fix .pre-commit-config.yaml formatting
- Add python 3.14 support, remove old license classifier
- Bump version to 3.7.2
## [3.7.0] - 2025-08-17

### 🚀 Features

- Add output-file option

### 🧪 Testing

- Add/rename output file tests

### ⚙️ Miscellaneous Tasks

- Fix pytest command
- Extract cached ffmpeg (#71)
## [3.6.1] - 2025-08-15

### 💼 Other

- Prevent pstdev crash on non-finite values (Python 3.13) (#69)
## [3.1.1] - 2022-12-18

### 📚 Documentation

- Update README.md [skip ci]
- Create .all-contributorsrc [skip ci]
- Update README.md [skip ci]
- Update .all-contributorsrc [skip ci]
- Update README.md [skip ci]
- Update .all-contributorsrc [skip ci]
## [0.1.0] - 2019-04-15

### 💼 Other

- Add VMAF
