# 0.1.14 — public beta candidate

- Startup-only Suite auto-fit; preserve manual window size after startup. Scrollbar remains conditional on overflow.
- Public documentation and original SVG artwork; community preset library added to roadmap only.
- Includes all local improvements from 0.1.6–0.1.13 (see below). No new analysis, OCR or Game Bar logic.

# 0.1.13 — local development (not published)

- Fit Suite after the window maps and layout settles; expand when newly visible content needs extra space and the monitor work area permits. Keep native scrollbar on overflow and respect manual shrinking. No change to Manager, OCR, capture or Game Bar.

# 0.1.12 — local development (not published)

- Game Bar click-through instructions and live status (pinned, enabled, disabled, unknown). Widget package 0.6.8.0 with existing identity and signing certificate. Status never blocks Smart Auto.
- No changes to Manager, OCR, capture or global decision lookup.

# 0.1.11 — local development (not published)

- Show a persistent OCR obstruction warning in Smart Auto and document overlay interference.
- Add automatic Agent Equipment recognition for the same global decisions as Inventory (B). No selected-agent detection or scoring changes.

# 0.1.10 — local development (not published)

- Fix layout of image-only Suite buttons (Settings, Back, disclosure arrows). Supply icons at construction and reserve space at scaled sizes.
- Retain 0.1.9 auto-fit and scrollbar behavior. Manager and game features unchanged.

# 0.1.9 — local development (not published)

- Size the initial Suite window to the measured content height at the current scaling, limited only by the Windows work area and native chrome.
- Hide the scrollbar whenever the whole active page fits. Show it again on overflow after resizing, navigation or expanding sections. Keep content width stable.
- Keep Disc Manager, themes, icons, OCR, capture and Game Bar unchanged.

# 0.1.8 — local development (not published)

- Settings and icon picker use in-window pages with back navigation and preserved scroll position.
- Native canvas + ttk scrollbar with relative dragging and wheel scrolling.
- Real Font Awesome Free 6.7.2 icons, local PNG masks and source SVGs; no icon fonts or extra runtime dependency.
- Refine spacing, disabled controls and disclosure arrows; keep themes, Manager and capture behavior.

# 0.1.7 — local development (not published)

- Suite UI migrated to CustomTkinter with rounded cards and controls, three independent themes, native Windows window controls, and responsive scrolling.
- Icon previews cached and picker prebuilt; live WM_SETICON and targeted shell shortcut refresh. Windows pinned-icon caching may still require restart or repin.
- Disc Manager: clear agent-search button (×); otherwise preserve 1.2.16.
- Existing analysis, capture, OCR and Game Bar logic retained.

# 0.1.6 — local development (not published)
- Add one-click clear to the agent/preset search field; keep all other Manager behavior unchanged. Cache icon picker previews and reuse the dialog; update both native window icon sizes and notify Explorer only for the changed icon. Windows pinned shortcuts can still require restart or re-pinning.
- Redesign Suite into three workflow panels, with Classic, Miyabi and Ellen Joe themes independent of icons. Check palette contrast and keep native window controls.
- Keep agent search and list scroll through preset actions, add collapsible editor sections, default Selected only, separate responsive stat panels, direct tier buttons and a second Save preset button. Preserve custom weights when the current tier is clicked.
- Add 12 circular icon variants with per-user selection, SVG originals, default Classic EXE/installer icon, selected window/shortcut icon, and Manager favicon on reload.
- Add first-run Hollow Archive guidance and a direct link next to inventory import and in Suite. Update the in-app quick start through Smart Auto.
- Clean up the privacy statement and split the current validation report from historical records.
- Add a local, allowlisted source-only archive export, separate from installer publication.
- Keep public beta 0.1.5, scoring logic, Assistant 0.6.4, Game Bar 0.6.7.0, data formats, installation identity and approved terms unchanged.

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
