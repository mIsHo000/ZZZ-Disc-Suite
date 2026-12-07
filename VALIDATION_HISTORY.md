# Historical validation records (0.1.0–0.1.5)

The following records describe what was known at each earlier build. Historical pending items are not current status.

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


## Local development 0.1.6–0.1.13

# Validation — 0.1.13 local development

- Startup auto-fit now runs after the window is mapped, with three measurements after layout settles. Content growth triggers another fit; manual shrinking is respected. Monitor work area and native chrome determine the height limit; the scrollbar is only visible on overflow.
- Actual Tk/Xvfb regression verifies delayed mapping, content growth, manual resize, reaching the work-area limit and scrollbar visibility. Full Python regression: 124 passed / 127 discovered, three Windows-only tests skipped. CustomTkinter unavailable locally; the capture controller tests use an import-only stub. Windows UI smoke test now checks startup fit after deiconify.
- Real Windows CustomTkinter rendering, monitor work-area/DPI placement and Game Bar integration still require a test on the build PC. Manager, OCR, capture and Game Bar widget unchanged from 0.1.12. Public release 0.1.5 remains unchanged.

## Previous version notes

# Validation — 0.1.12 local development

- Game Bar widget 0.6.8.0 reports the SDK pin and click-through settings once per second in a separate local status mailbox. Suite polls automatically; stale, absent, malformed or unsupported data is unknown. Status is advisory only and is hidden in Native mode. Existing verdict mailbox and recognition logic unchanged.
- Local regression under Xvfb: 123 passed / 126 discovered, three Windows-only tests skipped. CustomTkinter unavailable locally; the capture controller tests use an import-only stub. New Python tests verify state transitions, freshness, malformed records and separation from the verdict mailbox. Windows UI smoke tests include the new status label and Native mode visibility.
- UWP compilation, real widget heartbeat, click-through toggling and native UI must be tested on Windows. Public release 0.1.5 remains unchanged.

## Previous version notes

# Validation — 0.1.11 local development

- Add an always-visible Smart Auto warning about obstructing overlays, using the existing high-contrast warning color.
- Agent Equipment recognition uses a separate screen gate, dynamic one/two-line title offsets and the existing strict identity parser and global decision lookup. Manager and widget remain unchanged. Live Windows verification remains pending.

- Local regression under Xvfb: 118 passed / 121 discovered, three Windows-only tests skipped. CustomTkinter unavailable; capture controller tests use an import-only stub. Native GUI and capture remain unverified.
- Three supplied Agent Equipment screenshots were successfully parsed by local Tesseract and matched to test decisions at all four simulated supported resolutions (12/12). All were level 15; lower levels, Compare, other screens, and live resolution/DPI behavior need in-game verification. Only static UI anchor masks, not the original screenshots, are included.

## Previous version notes

# Validation — 0.1.10 local development

- Image-only controls use a vertical, centered layout, reserve enough room for the icon, and receive the CTkImage during construction. The original PNG masks and Font Awesome license are unchanged.
- Local regression under Xvfb: 112 passed / 115 discovered, three Windows-only tests skipped. CustomTkinter was unavailable; the non-GUI capture controller tests use an import-only stub. This is not a native rendering test.
- Added a Windows UI test for the actual Tk image labels of the Settings, Back and disclosure controls at widget scales 1, 1.25, 1.5 and 2, across all palettes. It checks that labels are mapped and large enough for the actual scaled image. This test runs during Build_Beta.bat and has not run locally.
- No change to Manager, OCR, capture, widget or 0.1.9 scrollbar logic. No public release authorized.

## Previous version notes

# Validation — 0.1.9 local development

- The Suite viewport uses the full window width. The native scrollbar is shown only when the current page exceeds the viewport height and occupies the existing right margin, avoiding a width/wrapping feedback loop.
- Startup height is measured after layout at the actual window width and DPI; the previous fixed 815 logical pixel maximum is removed. Later manual window resizing is respected.
- Regression: 112 passed / 114 discovered; two Windows-only tests skipped. CustomTkinter was unavailable locally; the capture controller imports used an import-only CTkButton stub, not a GUI rendering substitute.
- Actual Tk viewport tests under Xvfb cover short drag, wheel, collapse, resize, and hide/show behavior. Native Windows CustomTkinter rendering and window placement still require verification on the build PC.
- No changes to the Manager, OCR, capture, widget package, or signing identity. No public release authorized.

## Previous version notes

# Validation — 0.1.8 local development

- Suite changes only: internal Settings and icon pages, Font Awesome icons, native canvas/ttk scrolling and refined spacing. Disc Manager 1.2.16, capture/OCR, widget package, beta terms and signing identity remain unchanged.
- Real Tk tests under Xvfb verified short thumb drags, mouse-wheel scrolling and shrinking the scroll range after content changes. SVG-derived PNGs and recoloring were checked, as were all three palettes' text contrast.
- Regression: 110 passed / 112 discovered under Xvfb; two Windows-only tests skipped.
- Full native CustomTkinter rendering is not available in the authoring sandbox. Existing capture controller tests use an import-only CTkButton stub, not a rendering substitute. Windows-only smoke tests (including the internal navigation and theme changes) run during Build_Beta.bat.
- No public release authorized. Windows DPI, live taskbar icon refresh and full integration require testing on the build PC.

## Previous version notes

# Validation — 0.1.7 local development

- Windows native UI and taskbar behavior require validation on the build PC. CustomTkinter could not be installed in the authoring sandbox.
- Local regression: 108 passed / 110 total; 2 Windows-only tests skipped. CustomTkinter was unavailable; the CTkButton base was replaced with an import-only stub for the existing capture-controller tests, which do not construct UI widgets. Python syntax compilation passed. Chromium tests of the existing preset layout and the clear-search button passed. The real Windows UI smoke test is included in unittest discovery; frozen build also checks that CustomTkinter theme assets are present.
- No new public release is authorized.

## Previous 0.1.6 notes

# Validation — 0.1.6 local development

## Baseline
- Public beta v0.1.5 is the maintained public release. The maintainer reported that the application works on Windows after testing, including OCR and Game Bar.
- Base sources were taken from the downloaded v0.1.5 source archive. The approved BETA_TERMS.txt is preserved byte-for-byte. The existing public README onboarding content is carried into this development snapshot.
- Changes in 0.1.6 are app branding, independent Suite appearance, preset editor usability, first-run guidance, documentation and source-only export automation. No change to scoring JavaScript, OCR/capture matching, the Game Bar package, signing certificate, package version, data paths or JSON formats.
- Previous test history: [VALIDATION_HISTORY.md](VALIDATION_HISTORY.md).

## Current validation
- Python unittest discovery: 109 tests, 108 passed, one skipped (Windows-only).
- Tk icon picker tested under Xvfb: 12 options, applying Miyabi, persisting selection, and restoring default passed. Native Windows titlebar/taskbar/shortcut cache behavior and Inno/PyInstaller compilation remain unverified.
- Icon changes do not modify executable resources or the signed Game Bar package at runtime.

- UI palettes: WCAG contrast computation on normal/muted/accent/disabled text, panel and background, primary buttons and status colors; normal text >= 4.5:1 and control borders >= 3:1. Themes and icons persist independently.
- Chromium UI check (actual HTML with a mocked local storage API, not a live Windows backend): search survives built-in copy and user preset save, agent list scroll preserved at 500 px, Selected only defaults on and toggles, separate stat panels collapse independently, same-tier click preserves 1.65 weight, changed tier sets 1.00, equal-width desktop columns and single-column narrow layout; no JavaScript errors observed.
- Tk rendered under Xvfb with Windows overlay and OCR mocked, all three palettes viewed, display mode and settings/icon dialogs exercised. Real Windows DPI, native chrome, taskbar and live capture regression remain to be tested.
