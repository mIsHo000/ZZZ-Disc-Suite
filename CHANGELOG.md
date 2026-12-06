# 0.1.5 — OCR setup usability

- OCR Engine status and setup instructions with direct Tesseract 5.5.3 x64 download and release page.
- Background OCR check at startup and on demand; verifies version and English data.
- Custom executable selection; decisions can be loaded before OCR is ready.
- Rename Stop to Stop Smart Auto.
- Preserve widget package 0.6.7.0, capture worker and manager logic.

# 0.1.4 — distribution candidate
- Background capture with stale-frame/session invalidation; UI thread no longer waits for screen capture/normalization/gate.
- Separate OCR prerequisite; remove obsolete bundled OCR and FFmpeg plugin on upgrade.
- Frozen-runtime smoke test, exact tested top-level Python package pins, copy restored NuGet notices, copyright notice and draft terms.
- One-click build and evidence scripts. Widget version 0.6.7.0; retain .NET Native and certificate.
- Native Windows validation pending.

# 0.1.3 — public distribution candidate (not Windows-tested)
- Build UWP in normal Release .NET Native configuration; reject Debug/JIT framework dependencies.
- Increment widget version to 0.6.6.0 and installer version to 0.1.3.
- No analysis/OCR changes.

# ZZZ Disc Suite — Beta 0.1.2

- Fix Windows PowerShell 5.1 dependency array marshaling: JSON object with Paths property, explicit enumeration and per-path validation.
- Suite and installer version 0.1.2; widget payload remains 0.6.5.0 (unchanged).
- Preserve signing identity, existing data, and all working Suite/Manager features.
- ASUS test of 0.1.1 confirmed Manager features without running the game, but deployment of two missing frameworks exposed the array bug.

# ZZZ Disc Suite — Beta 0.1.1

Changes following Windows MSI tests of Beta 0.1.0:

- Retain the tested Inno Setup 6/7 detection and PowerShell Python argument quoting corrections.
- Reuse the exact original private beta signer. A missing Signing directory is recovered from the current user's certificate store; no new signing identity is generated.
- Optional Game Bar widget installation checks package/certificate fingerprints, requests consent and UAC only for importing the specific publisher to LocalMachine TrustedPeople, and verifies the full MSIX signature before installing as the original user.
- Use actual manifest dependencies; skip healthy, compatible installed frameworks and include only needed bundled frameworks. Verify selected dependency signatures; use ForceTargetApplicationShutdown, never force all applications to shut down. Log current-user registration and errors with timestamp/HRESULT/ActivityId when provided by Windows.
- Add offline package/dependency validation to the builder before Inno Setup.
- Suite window measures its content, wraps long text, and scrolls when necessary at smaller resolutions/high DPI.
- Suite/installer 0.1.1; widget 0.6.5.0, same GameBarBeta identity, visible name ZZZ Disc Assistant (Beta) to distinguish the older development widget. Existing user data and optional demo package retained.
- Replace old staged widget files on update without touching user data. Analyzer, OCR, overlay, storage and shutdown functionality unchanged.

## Build
Extract the included ZZZ_Disc_Suite_Beta_Builder folder over the existing author folder (overwrite source files only). Keep existing Build, Signing and Release. Close Suite first. Run Build_Beta.ps1 from that folder as the original build user. Output: Release/ZZZ_Disc_Suite_Beta_0.1.1_Setup.exe.

See VALIDATION.md for passed platform-independent tests and pending Windows validation. Do not distribute outside internal tests before checking third-party redistribution rights, especially the generated JIT Debug framework.
