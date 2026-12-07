![ZZZ Disc Suite — local Drive Disc analysis](docs/art/hero.svg)

[**Download for Windows**](https://github.com/mIsHo000/ZZZ-Disc-Suite/releases) · [Quick Start](QUICK_START.md) · [Changelog](CHANGELOG.md) · [Report a bug](https://github.com/mIsHo000/ZZZ-Disc-Suite/issues)

# ZZZ Disc Suite

A free, non-commercial, unofficial local Drive Disc analysis and inventory-review helper for Zenless Zone Zero. I made it because sorting hundreds of discs by hand gets tedious. Define your own priorities, evaluate your inventory consistently, and see recommendations while browsing discs in-game.

> [!IMPORTANT]
> **Hollow Archive is required for the initial inventory export.** [Download Hollow Archive](https://github.com/davezli/hollow-archive/releases/latest), scan your inventory and export a ZOD JSON file. It is a separate third-party tool, not included or controlled by Disc Suite. Review its documentation and risks independently. Tesseract OCR is only required for Smart Auto, not for Disc Manager.

## Get started

![Get started](docs/art/setup.svg)

![Workflow](docs/art/workflow.svg)

1. Download the Windows x64 installer from [Releases](https://github.com/mIsHo000/ZZZ-Disc-Suite/releases) and verify its SHA-256 against the release checksum.
2. Export a ZOD inventory JSON using Hollow Archive; import it into Disc Manager.
3. Configure agent presets, set alternatives and analysis rules. Run the analysis and review the results.
4. Export decisions and select **Load latest decisions** in Suite.
5. Optionally install Tesseract using the in-app OCR setup. Start Smart Auto and browse your discs. For Game Bar, open Win+G, pin the Disc Assistant widget and enable **Click-through** using the mouse icon. Suite reports the pin and click-through state when the updated widget is running.

See the [full Quick Start](QUICK_START.md) for installation, certificate and OCR details.

## What it does

![Disc analysis and live review](docs/art/features.svg)

- Custom agent presets, T1/T2/T3 priorities, weights and accepted main stats; 4pc/2pc alternatives, owned/wanted groups and team context.
- Actual and potential roll analysis with customizable thresholds, detailed filtering, sorting and decision exports. S-rank discs supported.
- Compact preset editor: collapsible sections, Selected only enabled by default, direct tier controls, preserved search/scroll position, clear-search button, and separate stat panels.
- Optional live recommendations via Xbox Game Bar or a native window. Smart Auto automatically detects Inventory (B) and Agent Equipment (disc selection). Both screens use the same global decision export, not the selected agent's build. Compare and other screens are not supported.
- Local project saving; no game login is required by Disc Suite. The app does not intentionally read game memory, inject code, send game inputs or dismantle discs. **You make every in-game decision yourself.**

## Appearance

![12 app icon variants and three independent themes](docs/art/appearance.svg)

Choose ZZZ Classic, Miyabi or Ellen Joe under Settings, independently of the twelve icon variants. The running window and shortcuts can use the selected icon; Windows may cache pinned shortcut icons (restart or repin if needed). The compiled EXE, installer and Game Bar package retain their compiled icons. Manager favicon updates on reload.

## Compatibility and safety

Windows 10/11 x64 (build 19041+), English game UI. Designed for 16:9 at 900p, 1080p, 1440p or 2160p; actual compatibility varies by hardware, screen mode and game updates. Native overlay is intended for windowed mode. Move overlays that obstruct OCR regions, including the Disc Assistant widget itself. Always review ambiguous or missing matches manually. This is a rule-based evaluator, not a full DPS optimizer.

The installer is unsigned. The optional Game Bar widget requires explicit consent and UAC to trust its specific self-signed publisher certificate in LocalMachine TrustedPeople; never disable Windows security. See [Quick Start](QUICK_START.md) and [Privacy](PRIVACY.md). Analysis and OCR run locally; optional artwork and effect-data requests contact third-party services. No guarantee of anti-cheat compatibility or account safety is made. Read the game's terms and fair-play rules before use.

## Roadmap

![What comes next](docs/art/roadmap.svg)

A future idea is an optional community preset library: share agent presets, disc-set presets, complete builds and collections, then import them as editable local copies. This is **planned, not implemented**, with no promised date. No account or inventory sharing is intended for this feature. Feedback will help decide whether it is worth building.

## Feedback and source

Use [GitHub Issues](https://github.com/mIsHo000/ZZZ-Disc-Suite/issues) and the [bug report guide](BUG_REPORT.md). Include app version, Windows version, GPU, resolution, scaling, display mode and sanitized logs; do not upload private inventory, session URLs or account details.

Source is available for inspection; it is not an independent proof of binary safety or an open-source license grant. See [Building](BUILDING.md), [Source review](SOURCE_REVIEW.md), [Beta terms](BETA_TERMS.txt), [Third-party notices](THIRD_PARTY.md), [Credits](CREDITS.md) and [Privacy](PRIVACY.md). ZZZ Disc Suite is not affiliated with or endorsed by HoYoverse or Microsoft. Game artwork, names and data belong to their respective rights holders.
