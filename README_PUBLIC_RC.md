# Public-distribution candidate — Beta 0.1.3 (NOT yet released)

Beta 0.1.2 is the version actually tested on MSI and ASUS. This candidate changes only UWP compilation to .NET Native, package/installer versions and a fail-closed framework guard. It is not a Windows-tested release. Do not distribute any installer until the author checklist is complete. A successful build is not permission to redistribute bundled binaries.

Build on the original MSI Windows user account. Keep `Signing`, `Build` and `Release` from the existing builder; do not export the signing key. Keep a backup of the working 0.1.2 sources. From this candidate folder:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Build_Beta.ps1
```

Expected installer: `Release\ZZZ_Disc_Suite_Beta_0.1.3_Setup.exe`. Widget version: 0.6.6.0. If the .NET Native compiler or manifest/guard fails, do not disable the guard or revert to Debug for public distribution. Preserve the error. This candidate does not change analysis, OCR or the manager UI. The 0.1.2 source and tests remain separately available for comparison. The legacy README and THIRD_PARTY are preserved for reference except for the candidate-specific notice.

The installer displays the proposed `BETA_TERMS.txt` on its license page; this text is explicitly an author-review draft. Test the installer with the draft, but before public distribution approve/revise the terms, remove the draft label and verify the actual third-party conditions. This is not a legal approval.
