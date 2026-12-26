# Prelearned release source update

This is a source overlay, not an installable game mod. Apply to the current modernisation checkout after committing existing changes. It does not contain a trained policy or private input data.

Before extracting, preserve old UI history: `git branch archive/standalone-manager`.

Extract the ZIP over the checkout root. ZIP extraction cannot remove obsolete files. After extraction, run the following from PowerShell at the repository root to remove the retired UI files (review any outstanding edits before removing them):

```powershell
git rm --ignore-unmatch -- manager/desktop.py manager/static/desktop.html manager/static/desktop.css manager/static/desktop.js manager/static/index.html manager/static/app.js manager/static/style.css manager/test_desktop_ui.py manager/test_desktop_ui.js
git rm --ignore-unmatch -- manager_entry.py launch-manager.cmd launch-manager.sh installers/install-windows.ps1 installers/install-linux.sh tools/release/build_manager.py tools/release/package_manager.py .github/workflows/manager-windows.yml docs/MANAGER-DESKTOP.md
.\.venv\Scripts\python.exe tools/release/check.py --node
git status --short
```

Keep the headless manager package, collectors, telemetry tools and integrations. Do not delete your actual private workspace, data, model checkpoints or existing server files. If a retired file was untracked, review and remove it manually; git rm only removes tracked files. Remove this APPLY-UPDATE.md after applying if not needed. The public package builder never includes it.

See docs/RELEASE.md for the reviewed prelearned package command. Do not enable public release solely because offline tests pass. Native HiveOps integration and live GSC validation remain outstanding.
