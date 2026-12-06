# ZZZ Disc Suite — v0.1.5 public beta

0.1.3 was reported working on ASUS, including in-game Game Bar OCR. 0.1.4 moves capture off the Tk thread, removes the optional FFmpeg video DLL, stops redistributing Tesseract DLLs, copies restored NuGet notices, and adds a one-click build. 0.1.4 was reported working on ASUS, including the window fixes. 0.1.5 adds an OCR setup panel, direct download, asynchronous verification and custom executable selection. No changes to analysis or manager algorithms.

For an official build, use the original signing account with existing signing key, Windows SDK 10.0.26100.0, Visual Studio UWP/.NET Native tools, x64 Python and Inno Setup 6/7. Keep Build, Signing and Release. Double-click Build_Beta.bat. Output: Release/ZZZ_Disc_Suite_Beta_0.1.5_Setup.exe. Widget version 0.6.7.0. In the author Build Kit, Collect_Release_Evidence.bat produces a new timestamped ReleaseEvidence_0.1.5_* folder. Preserve the existing signing identity. No Tesseract installation needed to build; Smart Auto needs an independently installed Tesseract with English data. Installer removes obsolete bundled OCR from the Suite app directory on upgrade; user data is not removed.

Read TESTER_README.md, BETA_TERMS.txt, COPYRIGHT_NOTICE.txt and THIRD_PARTY.md. The maintainer reported successful Windows testing of 0.1.5. Third-party rights and compatibility with other hardware are not guaranteed. Do not publish private signing keys, data, Build or Release folders as source.

Independent reviewers need their own signing certificate and matching identity/pin changes. The official private key is never distributed.
