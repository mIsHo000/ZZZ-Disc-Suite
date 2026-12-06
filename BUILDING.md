# ZZZ Disc Suite — Beta 0.1.3 public-distribution candidate

This source/build kit is for the author and source reviewers. **Not a validated public release.** Read `README_PUBLIC_RC.md` before building. Beta 0.1.2 is the Windows-tested baseline; 0.1.3 changes widget compilation to Release .NET Native, adds a debug/JIT guard, and presents draft beta terms in Setup. Analysis/OCR and Manager behavior are unchanged.

## Build on Windows x64
Requirements: Visual Studio with UWP C# tools and .NET Native compiler, Windows SDK 10.0.26100.0, x64 Python, Tesseract x64 with English data, Inno Setup 6/7. The official build requires the original publisher certificate and non-exportable private key on the original author's Windows user account. Keep `Signing`, `Build` and `Release` from the existing kit; don't export the private key.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Build_Beta.ps1
```

Optional overrides: `-OcrDir`, `-InnoCompiler`, `-Python`. Expected output `Release\ZZZ_Disc_Suite_Beta_0.1.3_Setup.exe`; Game Bar package version `0.6.6.0`. Build stops on missing/Debug/JIT frameworks. Do not remove the guard to obtain a public installer. The official signing thumbprint is a public identifier, not a secret. Independent build/reproducibility requires the reviewer's own certificate and matching identity/pin changes; the official key is never distributed.

The builder bundles Python, Tesseract and the emitted UWP dependencies. The main setup is unsigned by default, while the widget uses the pinned self-signed publisher and explicit trust/UAC. Before external sharing, verify the exact bundled binary licenses and data/art rights, approve beta terms, test on Windows and publish hashes of the exact final installer. See `THIRD_PARTY.md` for review notes. Do not upload Build, Release, Signing, private keys, local test data or environment caches into the source repository.

Storage: `%LOCALAPPDATA%\ZZZDiscSuite\App` and `Data`; the Manager uses a loopback-only random port and secret URL. The optional widget uses Windows-managed package storage. See `TESTER_README.md` for usage/removal.
