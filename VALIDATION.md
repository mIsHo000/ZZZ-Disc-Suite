# Beta builder validation
- Baseline: Disc Manager 1.2.15, Disc Assistant 0.6.4, previously tested Game Bar widget.
- 65 Python unit tests passed (58 existing OCR/parser/matching/capture-gate/bridge tests + 7 new real HTTP storage tests). Existing overlay and OCR functions otherwise retained; deployment identity changed for the beta.
- Chromium actual UI clicks with simulated storage transport: import, save project, inventory export, Results analysis, decision export, CSV export; zero JS exceptions. 1,704/1,704 decision rows identical to baseline for fingerprint, classification, algorithm classification, action, reason, preset, T1, T2, maximum T1 and evaluated presets. Python VerdictIndex accepted all 1,704 exported rows. No private inventory or exported decisions in this build kit.
- HTTP tests independently exercised the real loopback server and atomic file writes, checked unique project backups, correct export paths, rejected invalid payload / cross-origin / invalid token / unapproved filename. Actual Chromium navigation to the loopback HTTP server was blocked by the test environment (ERR_BLOCKED_BY_ADMINISTRATOR), so end-to-end browser-to-real-server testing is pending on Windows.
- Windows-only operations not tested: PyInstaller frozen EXE, DXcam bundled native DLLs, bundled Windows Tesseract, UWP MSBuild packaging, MSIX signing/sideloading, Inno Setup compile/install/uninstall, Game Bar beta identity, certificate wizard. A successful build and clean Windows machine test are release gates. This file is a build kit validation report, not a finished signed installer certification.

## Beta 0.1.1 — validation performed for this revision
- User's Beta 0.1.0 MSI test confirmed successful Windows build with Inno Setup 7.1.1, valid MSIX signature, manual import of the exact publisher in LocalMachine TrustedPeople, then successful direct Add-AppxPackage with ForceTargetApplicationShutdown and no DependencyPath. User confirmed Game Bar visibility and no detected leftover suite/Python/Tesseract processes after closing. The old GameBarDemo package and the newer GameBarBeta have different identities.
- 85 Python unit tests passed locally (65 pre-existing plus 20 deployment tests). New tests use synthetic MSIX manifests and mocked Windows operations, including installed compatible frameworks, clean install, incompatible version/architecture/publisher/status, missing and transitive dependencies, fingerprint mismatch, consent, no unnecessary UAC/dependencies, and no downgrade. They do not execute Windows certificate or AppX APIs.
- Tkinter layout smoke tests with a mocked NativeOverlay and work-area API, on Linux/Xvfb at 1920x1080 and 1366x768, simulated scaling 100%, 125%, 150%, 200%. Checked initial child widths and scroll access with long status messages/filenames, all passed. Native Windows theme/DPI behavior is still to be checked.
- Original analysis HTML, OCR, capture, game bridge, storage and overlay code unchanged. Installer identity and storage paths unchanged; widget package version bumped to 0.6.5.0 with the same beta package family and signer, display name marked Beta. The original signer thumbprint is pinned and the builder refuses to silently generate another key.
- The prior generated package manifest explicitly requires Microsoft.NET.CoreFramework.Debug.2.2, Microsoft.NET.CoreRuntime.2.2 and Microsoft.VCLibs.140.00 under the existing JIT build configuration. The build now checks offline dependency closure from actual produced manifests before running Inno Setup. The Debug runtime distribution license is still to be reviewed before external distribution.
- Pending: native Windows 0.1.1 build, Inno Setup compilation of updated script, UAC trust workflow (including clean-user and declined consent), MSIX deployment from the frozen EXE, correct beta widget registration and visual behavior, clean ASUS installation, OCR/capture and data retention, uninstall/reinstall. PowerShell commands were reviewed but could not be executed or parsed by PowerShell in this Linux environment. Do not treat this kit as a verified final Windows installer.

## Beta 0.1.2
- ASUS user report: main Suite, Manager, presets, groups, analysis settings, exports and fetching latest data work without the game. Widget deployment failed when two dependency paths were joined.
- Fix isolates the JSON Paths property and explicitly enumerates each string, validates each file, and logs dependency count. Widget version and certificate unchanged.
- Native Windows PowerShell deployment and game functionality remain unverified for this revision.

- Regression suite: 85 passed on Linux, one Windows-only regression test skipped. The new Windows test exercises the actual shared PowerShell parser with zero through three dependency paths containing spaces, and runs automatically during Build_Beta.ps1 unittest discovery.

## 0.1.3 public-distribution candidate, 2026-12-06
Local source tests: 91 total, 90 passed, 1 skipped (Windows-only PowerShell 5.1 argument marshaling). Includes five new synthetic-manifest tests of the public guard: valid Native dependency, missing Native dependency, required Debug, unused Debug, and JIT runtime rejection. This is not an actual UWP Native compile, signed MSIX verification or Windows installation test. At that revision, the proposed terms/license page had not yet been tested in Inno Setup. The previous Windows result for 0.1.2 does not certify 0.1.3.


## 0.1.4 distribution candidate
- User reported 0.1.3 worked on ASUS, including widget installation and several dozen in-game disc reads; Suite title-bar controls sometimes did not respond. Root cause not reproduced.
- Source tests: 95 total, 94 passed, one skipped (Windows PowerShell 5.1). Capture worker tests cover nonblocking poll, focus change, session invalidation and valid frame delivery. Existing selection and OCR logic regression tests pass.
- Windows-only build smoke test added; it checks frozen imports and RGB conversion after removing the optional FFmpeg video plugin. It does not exercise DXGI, actual Windows title-bar events, OCR, UWP or Inno.
- Retest on ASUS: fresh installation, separately install Tesseract with English data, install/update widget, open browser manager, import/export, Smart Auto, fullscreen 1080p, minimize/restore/maximize/close while idle and active, process cleanup. Check real final binary manifests and license notices before public distribution.
- Tesseract is no longer bundled. This reduces redistribution scope but adds a separate user-installed prerequisite for Smart Auto.

## 0.1.5 public beta
- Maintainer reported successful functional testing on Windows. The final terms were approved and editorial notes removed; no functional code changes were made for this installer refresh.
- The audited stage is reused with updated documentation. The final installer must be compiled and checked on Windows.
