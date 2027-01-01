# Sentry build configuration

RAM and CPU TaskMan use the same Sentry project. On Windows, source runs and PyInstaller builds read the current user's generic credential `VibeWare/Production/Sentry/taskman`, or the `TASKMAN_SENTRY_DSN` process environment variable. The credential belongs to that Windows account on that PC. On Linux or another runner, provide the variable from an approved local secret store. Do not commit its value or put it on a command line.

The PyInstaller builder writes a temporary module in an ignored build directory and removes it after the bundling command. Bundled executables use the generated destination without reading an environment or Credential Manager override at runtime. The distributed executable still contains a recoverable destination. Packaging stops when the destination is missing; set `VIBEWARE_ERROR_REPORTING=off` only for an intentionally disabled build. The same setting disables runtime reporting.

Direct source runs and Python wheel or source distributions do not contain a generated destination: configure the local credential on Windows or the environment variable on Linux for reporting. The GitHub Actions release workflow passes the repository secret `TASKMAN_SENTRY_DSN` to both Linux package builders. Configure the same variable from an approved secret store for local Linux builds.
