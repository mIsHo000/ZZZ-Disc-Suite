# Source review map

The matching source snapshot contains the readable application source and build scripts, not the private signing key or third-party binary distributions. `Assistant/manager.html` contains the shipped JavaScript engine, UI and CSS in one file (not minified); separate earlier development files mentioned in its embedded guide are not part of this snapshot. Python source and C#/XAML widget source are included.

- `Assistant/manager.html`: import, analysis rules, presets, external resources and exports.
- `Assistant/manager_server.py`, `suite_storage.py`: loopback endpoints and local storage.
- `Assistant/disc_assistant.py`, `overlay_core.py`, `gui.py`, `native_overlay.py`: capture/OCR, lookup and UI.
- `Assistant/gamebar_bridge.py`, `widget_install.py`: local widget communication and optional certificate/package setup.
- `Widget/DiscWidget`: Game Bar source and package manifest.
- `Build_Beta.ps1`, `Installer.iss`: build and packaging recipe.
- `Assistant/test_*.py`: automated tests.

The official build deliberately requires the original author's certificate and private key. This prevents accidental publisher rotation. It is not a reproducible-build guarantee. Independent reviewers can inspect the code without that key; rebuilding with their own certificate requires changing the pinned thumbprint, signing identity/reference, and preferably using a separate package identity so it cannot collide with official installs. Do not request or distribute the original private key. No source license is asserted by this draft; the maintainer must choose one for their own code if they want to authorize reuse. Third-party data/artwork/software rights remain separate.

The `PUBLIC_DRAFT` source included in this preparation bundle is 0.1.3 RC, not the already tested 0.1.2 source. The original 0.1.2 archive is retained in the author-only materials. The public release must tag the exact version actually built and tested. The RC changes the UWP toolchain, versions, framework guard and draft installer terms; it does not change disc evaluation or OCR.
