# ZZZ Disc Suite — community beta

**A local Drive Disc analysis and inventory-review helper for Zenless Zone Zero.**

I made this because sorting a large Drive Disc inventory by hand gets tedious. I wanted to set my own priorities for the characters I actually use, evaluate discs consistently, and see the result while reviewing the inventory in-game rather than switching back and forth between windows.

## What it does
- Import a compatible Hollow Archive inventory JSON (Hollow Archive is a separate tool and is not included).
- Configure character presets, 4-piece/2-piece set alternatives, owned/wanted preset groups and weighted stat priorities; use team context where supported.
- Analyze S-rank discs, show actual and potential rolls, classify results and suggest which discs deserve locking, keeping or manual review.
- Save projects, settings and exports locally; load the latest decision export into the desktop Suite.
- Optional Xbox Game Bar widget or native window: automatically recognize the currently displayed disc using screen capture and OCR, then display the matching recommendation. **You press Lock/Discard yourself. No automatic dismantling, key presses or mouse clicks.**

The browser UI is local; it is not a hosted service. No HoYoverse account login is needed by Disc Suite. Optional artwork and game-data refresh requests use third-party sites. See [PRIVACY.md](PRIVACY.md).

## Download and setup
**Release candidate: no public installer is approved yet.** The 0.1.3 build and redistribution review must be completed before publication.
Download the Windows x64 setup from the repository's **Releases** page, not from reuploads. Check the version and published SHA-256. Read [QUICK_START.md](QUICK_START.md), especially the optional Game Bar certificate prompt. The source is available for inspection in this repository; a public certificate is not the developer's signing key. Source visibility is not an independent security audit or proof that a binary was built from it. The installer is not publicly code-signed unless the release notes explicitly say otherwise.

## Compatibility
Windows 10/11 x64 (Windows build 19041 or newer); English game UI; designed for 16:9 at 900p, 1080p, 1440p or 2160p. Fullscreen 1080p with Game Bar has been tested on an RTX 3080 laptop in the 0.1.2 baseline. Other modes/resolutions and hardware need broader testing. Native overlay is intended for windowed mode. Game patches may change inventory layout and break OCR. S-rank discs are supported; unknown sets or ambiguous results must be reviewed manually. This is a rule-based evaluator, not a full build/DPS optimizer.

## Feedback
Use GitHub Issues and [BUG_REPORT.md](BUG_REPORT.md). Include release version, Windows version, GPU, resolution, scaling, display mode, reproduction steps and sanitized logs only. Do not upload inventory files, private session URLs or account details by default.

## Important
This is an unofficial fan-made project, not affiliated with or approved by HoYoverse or Microsoft. No guarantee of account safety or anti-cheat compatibility is made. Read the game's terms and fair-play rules before use. Never disable anti-cheat or Windows security. Always inspect recommendations before changing or dismantling a disc. Third-party names, artwork and data belong to their respective owners; see [CREDITS.md](CREDITS.md). Source licensing is stated separately by the author; do not assume an open-source license just because code is visible.

For source reviewers of this draft: the proposed beta terms are in `BETA_TERMS.txt`; the maintainer must approve them and clear redistribution rights before publishing a binary. Build recipe: [BUILDING.md](BUILDING.md).
