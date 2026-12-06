# ZZZ Disc Suite — community beta

**A local Drive Disc analysis and inventory-review helper for Zenless Zone Zero.**

I made this because sorting a large Drive Disc inventory by hand gets tedious. I wanted to set my own priorities for the characters I actually use, evaluate discs consistently, and see the result while reviewing the inventory in-game rather than switching back and forth between windows.


## Before you start — Required inventory export

**You need a Hollow Archive inventory export before using ZZZ Disc Suite.**

[Download Hollow Archive](https://github.com/davezli/hollow-archive/releases/latest)

1. Scan your ZZZ account using Hollow Archive.
2. Export your inventory as a ZOD JSON file.
3. Open ZZZ Disc Manager and import the JSON file.
4. Configure your presets and analysis settings.
5. Run the analysis and export your decisions.
6. Optionally, load the decisions in Suite and start Smart Auto for live in-game recommendations.

Hollow Archive is a separate third-party tool and is not included in Disc Suite. Follow its own instructions and review its risks independently.

Tesseract OCR is only required for Smart Auto, not for Disc Manager.

## What it does
- Import a compatible Hollow Archive inventory JSON (Hollow Archive is a separate tool and is not included).
- Configure character presets, 4-piece/2-piece set alternatives, owned/wanted preset groups and weighted stat priorities; use team context where supported.
- Analyze S-rank discs, show actual and potential rolls, classify results and suggest which discs deserve locking, keeping or manual review.
- Save projects, settings and exports locally; load the latest decision export into the desktop Suite.
- Optional Xbox Game Bar widget or native window: automatically recognize the currently displayed disc using screen capture and OCR, then display the matching recommendation. **You press Lock/Discard yourself. No automatic dismantling, key presses or mouse clicks.**

The browser UI is local; it is not a hosted service. No HoYoverse account login is needed by Disc Suite. Optional artwork and game-data refresh requests use third-party sites. See [PRIVACY.md](PRIVACY.md).

## Download and setup
**Version 0.1.5 — beta.** Download the Windows x64 setup from [Releases](../../releases). Verify the SHA-256 and read [QUICK_START.md](QUICK_START.md). The optional live overlay requires a separate Tesseract OCR installation; the Manager works without it. The installer is unsigned; the optional Game Bar widget uses a self-signed publisher certificate and explicit consent. Source is provided for inspection, not as a guarantee of binary safety or game-policy compliance.

## Compatibility
Windows 10/11 x64 (Windows build 19041 or newer); English game UI; designed for 16:9 at 900p, 1080p, 1440p or 2160p. Fullscreen 1080p with Game Bar has been tested on an RTX 3080 laptop in earlier beta testing. Other modes/resolutions and hardware need broader testing. Native overlay is intended for windowed mode. Game patches may change inventory layout and break OCR. S-rank discs are supported; unknown sets or ambiguous results must be reviewed manually. This is a rule-based evaluator, not a full build/DPS optimizer.

## Feedback
Use GitHub Issues and [BUG_REPORT.md](BUG_REPORT.md). Include release version, Windows version, GPU, resolution, scaling, display mode, reproduction steps and sanitized logs only. Do not upload inventory files, private session URLs or account details by default.

## Important
This is an unofficial fan-made project, not affiliated with or approved by HoYoverse or Microsoft. No guarantee of account safety or anti-cheat compatibility is made. Read the game's terms and fair-play rules before use. Never disable anti-cheat or Windows security. Always inspect recommendations before changing or dismantling a disc. Third-party names, artwork and data belong to their respective owners; see [CREDITS.md](CREDITS.md). Source licensing is stated separately by the author; do not assume an open-source license just because code is visible.

Read the [beta terms](BETA_TERMS.txt) and [third-party notices](THIRD_PARTY.md). Build recipe: [BUILDING.md](BUILDING.md).
