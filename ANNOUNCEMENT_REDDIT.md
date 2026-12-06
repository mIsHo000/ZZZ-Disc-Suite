# I built a local Drive Disc manager + optional Game Bar overlay — looking for beta testers

I made **ZZZ Disc Suite** because managing a growing Drive Disc inventory was becoming tedious. Existing tools can be very useful, but I wanted a workflow focused on deciding which discs are worth keeping for the characters I actually play or plan to build, rather than evaluating every piece against one generic score.

The result is a local Windows app with a browser-based manager and an optional Xbox Game Bar widget. You import a compatible Hollow Archive inventory, choose your presets and stat priorities, run the analysis and export the decisions. While you browse discs in-game, the overlay can identify the currently visible disc through screen capture and OCR and show its recommendation.

**Features:** customizable 4pc/2pc alternatives and stat weights; owned/wanted character groups; actual/potential roll evaluation; filters and manual overrides; local project saves; Game Bar/native window verdicts.

**What it doesn't do:** it doesn't log into your account, read game memory, inject code into the game or send keyboard/mouse inputs in the reviewed source. It doesn't automatically lock or dismantle discs. The analysis is a recommendation, not an optimal loadout solver. The external inventory exporter is a separate project.

Earlier beta versions were tested on two different Windows laptops, including fullscreen 1080p on a second PC without the build tools. I'm looking for feedback on other GPUs, screen resolutions, UI scaling and general workflow. It's still a beta, so please check every recommendation before acting on it.

I've made the source available for inspection because I understand why people would be cautious about downloading an executable from a stranger. The optional Game Bar widget uses a private beta publisher certificate, which is explained in the installation guide. This is not an official HoYoverse tool, and I cannot promise it is risk-free for your account. Optional external artwork/data requests are disclosed in the privacy notes.

Smart Auto requires a separate Tesseract OCR installation; the browser-based Manager does not.

**Download, source and instructions:** https://github.com/mIsHo000/ZZZ-Disc-Suite/releases

Bug reports and suggestions are welcome through GitHub Issues. Please include the version, resolution and display mode, but redact personal information and don't post your full inventory or account details.
