# ZZZ Disc Suite — 0.1.14 public beta candidate

This is the v0.1.14 candidate. Build and verify it before publishing a new pre-release. Do not overwrite any previously published release.

On the original MSI Windows account with the existing signing key, keep Build, Signing and Release. Close Suite and back up Data and the current Builder. Extract this kit over the existing Builder, then double-click Build_Beta.bat. The build uses x64 Python, Visual Studio UWP/.NET Native tools, Windows SDK 10.0.26100.0 and Inno Setup 6/7. No administrator privileges are required for the build. CustomTkinter and darkdetect are installed automatically into the build virtual environment and their required assets are bundled by PyInstaller. A Windows GUI smoke test runs before packaging.

Output: `Release/ZZZ_Disc_Suite_Beta_0.1.14_Setup.exe`. Install as an update to retain your projects and settings. The Game Bar package is updated to 0.6.8.0 and uses the existing signing identity. Do not remove the signing key or create another certificate. Tesseract is an external prerequisite only for Smart Auto. Hollow Archive is needed to acquire the initial inventory JSON.

Double-click Collect_Release_Evidence.bat for a timestamped local audit before preparing the GitHub draft. Export_Source.bat creates a source-only ZIP without publishing or modifying GitHub; see SOURCE_EXPORT.md. Independent reviewers must use their own signing certificate and adjust the matching identity/pin. The official private key is never distributed.

Native Windows compilation and the titlebar, taskbar, installer, browser favicon and update behavior in this version require testing. See VALIDATION.md. The approved beta terms remain unchanged; third-party rights are not guaranteed.

For the official repository, run `Prepare_GitHub_Release.bat` after building, testing and collecting fresh evidence. It requires the already authenticated GitHub CLI and Git. The source commit becomes public only after explicit PUSH confirmation; the release remains a draft until manually published. This helper checks recorded source and installer hashes, not legal clearance or reproducible compilation.
