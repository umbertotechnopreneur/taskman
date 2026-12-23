# Manual verification and packaging

Use the manual GitHub Actions controls to select the platform for validation or packaging. Python checks use 3.13 by default. Select tests or the full Python matrix only when required. Release publication requires the version tag, all supported targets, and the explicit publication option.

Inside `ramtaskman/`, run `uv build` for local Python distributions and `uv run --locked python -m unittest discover -s tests -v` for requested local tests. The packaging entry point is `tools/build_release.py` in that same directory. These commands do not launch GitHub Actions.

Package artifacts are retained per workflow, ref, channel and target only after the replacement set is available. Existing GitHub Release assets are managed independently.
