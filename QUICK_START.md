# Quick start — ZZZ Disc Suite beta

## 1. Install
- Download the release's Windows x64 Setup.exe and compare its SHA-256 with the release's `SHA256SUMS.txt`. Example in PowerShell: `Get-FileHash "C:\path\to\Setup.exe" -Algorithm SHA256`.
- Run the verified installer. Main app installs per user; you do not need Visual Studio, Python or a developer build kit. If Windows warns that the unsigned installer is from an unknown publisher, do not bypass the warning blindly. Verify the source and hash, or choose not to install.
- Launch **ZZZ Disc Suite** from Start. Choose Open Disc Manager. Keep the desktop app running while using its browser page; use one tab to avoid conflicting autosaves.

## 2. Import and analyze
1. Export your inventory using the separate compatible Hollow Archive tool. Disc Suite does not include, control or certify it. Follow that project's instructions and evaluate its risks independently.
2. In the Manager, import the inventory JSON. Select the characters/presets you want to evaluate, set 4pc/2pc alternatives and priorities, and choose the analysis scope. Review defaults: characters you do not enable may need discs you otherwise discard.
3. Run analysis. Review GOOD, GREAT, GOD, DISCARD, MISMATCH and UNCLASSIFIED. Use filters, sort or Table view. Inspect main stat, substats, actual/potential points and flags. DISCARD is a suggestion, not a deletion command.
4. Click the highlighted **Export decisions (JSON)** button. Return to Suite and click **Load latest decisions**. If your inventory or rules change, re-export and reload.

## 3. Optional live overlay
First configure **OCR Engine** in Suite. OCR reads disc stats from the screen locally; it is required for Smart Auto, not for the Manager. Click **Download Tesseract 5.5.3 (x64)**, run the external installer with English data, then click **Check OCR installation**. Use **Browse tesseract.exe** for custom locations. Wait for OCR ready. [Recommended installer](https://github.com/tesseract-ocr/tesseract/releases/download/5.5.3/tesseract-ocr-w64-setup-5.5.3.20260724.exe).

**Game Bar:** click **Install / update Game Bar widget**. On a new PC, the app explains the private beta certificate and requests consent plus a Windows UAC prompt. Confirm that the publisher is `CN=ZZZDiscAssistantLocal` and verify the published certificate thumbprint: `98107FD525372A93D7EF7B987ECBCFFAFCA04985`. It is installed only into Local Computer > Trusted People, not Trusted Root. Trust applies to packages signed by that publisher certificate. Decline if uncomfortable; use Native window mode instead. No Windows security settings should be disabled. Game Bar itself must be installed/enabled; use Microsoft Store to install/update it if necessary.

Press **Win+G**, open **ZZZ Disc Assistant (Beta)** from the widget menu and pin it. Keep the widget away from the right-hand disc details panel. Unpin the old GameBarDemo widget if present. In Suite, select Game Bar and click **Start Smart Auto**. Return to the game and open Drive Disc Storage (B). Browse discs manually. The widget shows a recommendation when the visible disc matches the exported decision. If it says no match, ambiguous or unreadable, do not assume the disc is safe to discard. The tool does not send game inputs.

**Native window:** select Native window if you do not want the optional certificate or widget. Intended for windowed game mode. Click Start Smart Auto after loading decisions. Alt+Tab to Suite and click Stop Smart Auto to end the capture session.

## 4. Back up, troubleshoot and remove
- Save project makes a separate backup. `Open data folder` opens `%LOCALAPPDATA%\ZZZDiscSuite\Data` (Imports, Projects, Exports, Logs, Diagnostics). Autosave and latest decisions are overwritten; keep backups of important projects.
- If the widget fails to install, open `Data\Logs\widget-install.log`. If resources are in use, close only named applications after saving work and retry. Do not disable antivirus, change execution policy or manually install random frameworks.
- For OCR errors: use English, a supported 16:9 resolution and visible right-hand detail panel; check that a current decisions file is loaded. Save a diagnostic only when needed. Review screenshots/logs before sharing.
- Close Suite and uninstall it via Settings > Apps. Uninstall the optional widget separately. Project data is retained; delete it manually only if you want to lose it. If no other release needs the beta publisher certificate, remove only that exact thumbprint using `certlm.msc` > Trusted People > Certificates. Leave shared Microsoft frameworks alone.

For game-account risk, limitations and third-party resources see README.md and PRIVACY.md. This software is unofficial and has not been approved by HoYoverse.
