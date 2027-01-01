# Changelog

> Development and verification: Linux and Windows. macOS is experimental,
> untested and unvalidated by the project because we have no Mac available.

## 0.1.7

- Write release checksum files with LF line endings on Windows.

## 0.1.6

- Refresh both Windows MSI installers with new progress and maintenance screens.
- Add an option to start RAM TaskMan when an interactive installation finishes.

## 0.1.5

- Sign the Windows portable executable and both MSI installers with Certum.
  GitHub Actions verifies the signature, timestamp, and matching executable
  payload before publishing a release.
- Add terminal themes, appearance shortcuts, and a file picker for opening and
  saving region captures.
- Keep the RAM value visible on narrow dashboards when `--ram-price` is set.
- Separate dashboard table preparation, comparison state, memory measurement
  scheduling, and shared memory bar rendering.

## 0.1.3

- Open the interactive monitor in full diagnostics and show a guide to four
  shortcuts on first launch.
- Redesigned the compact dashboard for an 80 × 24 terminal. System RAM, the
  sample time, measurement coverage, and the table are visible together.
  The footer shows shortcuts for the current view. Press `m` to switch views.
- Put the primary memory metric beside each application or process name.
  It defaults to PSS on Linux and USS on Windows. Sorting skips unsupported
  metrics. When measurements are unavailable for every application, the
  dashboard shows the list by name and offers a shortcut to the process view.
- Simplified Before/After region comparisons. Press `b` to mark the Before
  sample, then `c` to capture After when needed and compare. `Esc` returns to
  the region map and restores your selection. Save one sample or a pair of
  distinct samples for offline review.
- The experimental Windows region view focuses on virtual address ranges.
  Comparisons open with virtual address space as the selected metric.
- The dashboard computes application groups once per sample and updates
  changed cells in place when the columns and row order stay the same.
- Updated interface labels and built-in help in all ten languages.
- Archived CPU TaskMan in the repository and removed it from active build and
  release workflows. The TaskMan-named Windows and Debian installers now
  package RAM TaskMan only and retain their existing package identities.

## 0.1.2 — December 13, 2026

- Moved RAM TaskMan into the TaskMan repository alongside experimental CPU
  TaskMan. The `ramtaskman` command and standalone packages remain available.
- Added an optional combined Windows x64 MSI and Debian amd64 package. Each
  suite installer includes both separate terminal commands.
- Reworked the project README and gallery and updated the documentation links
  for the new repository layout.

## 0.1.1

- Added a Windows x64 MSI for the current user, with a Start menu shortcut and
  `ramtaskman` on the user `PATH`. Uninstall removes the shortcut and `PATH` entry.
- Kept the Windows and Linux x64 portable ZIPs and Debian amd64 package.
- Added seven-day support diagnostics in About and localized the RAM valuation
  options and error messages.
- Stabilized the A/B comparison close test on Windows.
- Fixed stale inspector details and filter counts after a failed scan. The
  dashboard shows the error until the next successful sample.
- Sampling backoff now distinguishes permission denials from unavailable
  counters and still retries slow reads after a delay.
- Memory sorting evaluates the selected metric once per row and keeps zero-byte
  readings ahead of missing values.
- Shortened the READMEs and added screenshots of the running Windows dashboard
  and built-in help.
- Included both screenshots in the native packages and fixed the packaged
  README links to the start guide, translations and documentation.

## 0.1.0 — November 17, 2026

- First native x64 portable ZIPs for Linux and Windows, plus a Debian amd64
  package. Python/dependencies and their notices are included, with SHA-256
  checksums. Release publication waits for the test matrix and bundle checks.

- README badges, VibeWare footer and manifesto link; clearer introduction to
  per-app RAM cost estimates using a price supplied by the user.
- English as the main README and public documentation language; the Italian
  README remains available through the language selector.
- Documentation reorganized with an index, contribution guide and third-party
  notices; reuse and redistribution encouraged under MIT, retaining credits.
- Source archive includes guides, images, tools, tests and lockfile; MIT and
  notices are also included in the wheel, without changing runtime dependencies.
- New cover and synthetic gallery with updated captures, A/B comparisons and
  ten languages; optional PNG rendering reproducible through the lockfile.
- Operational handoff separated from history; localized READMEs aligned with
  local RAM valuation options and the F1 About screen.
- RAM-focused terminal adaptation of gputaskman, with system and process counters
  and application grouping; upstream attribution and license in the README.
- Linux: OS category bar, PSS/RSS details and region map with filters, search,
  zoom and A/B comparison. Windows: experimental virtual ranges. macOS:
  general counters, without a region provider.
- Offline capture saving and replay, with explicit missing data.
- Optional sampling budget, paginated tables and local benchmarks.
- Windows verification procedures and macOS guidance for external contributors;
  macOS excluded from internal verification and CI.
- Local verification of isolated distributions and cross-platform CI configuration;
  no PyPI release.
- Names and executables read from native metadata, avoiding psutil's implicit
  command-line and executable-path fallbacks.
- READMEs and app text in ten languages, selected with `--language`: dashboard,
  details, regions, help, footer, CLI and backend/capture diagnostics. Identifiers,
  OS details and previously saved text retain their original form. Local Linux
  checks cover the CLI, multilingual UI, serialization and distribution;
  translations still require native-speaker review.

The README and development plan record measurement, compatibility and verification
status and limitations. Version 0.1.0 is experimental.
