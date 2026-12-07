# Third-party notices and distribution review — 0.1.14 release candidate

Original source and third-party material have separate rights. See COPYRIGHT_NOTICE.txt.

- Python: PSF; Pillow: HPND and bundled notices; NumPy: BSD and bundled notices; DXcam: MIT; OpenCV: Apache-2.0 plus wheel notices; PyInstaller: GPL with bootloader exception. Build copies exact installed distribution notices and metadata to Licenses. Retain all notices, including notices for components not shipped, when supplied by upstream.
- The Windows OpenCV FFmpeg video plugin is deliberately removed from the staged installer; a frozen-runtime RGB conversion test and file-name guard run before packaging. This is not a proof of absence of all LGPL code; review exact remaining binaries and wheel terms.
- Tesseract is an external optional prerequisite for Smart Auto, not redistributed with this build. Obtain the Windows installer via https://github.com/tesseract-ocr/tesseract/releases/download/5.5.3/tesseract-ocr-w64-setup-5.5.3.20260724.exe. Tesseract engine Apache-2.0; its installer and dependencies have their own terms. Manager does not require OCR. Suite does not download the installer or modify system OCR settings.
- Microsoft Game Bar SDK and UWP .NET Native: exact restored NuGet notices and metadata copied to Licenses/NuGet. Distribution remains subject to their actual terms and redistributable lists. See https://github.com/microsoft/dotnet/blob/main/releases/UWP/LICENSE.TXT and https://www.nuget.org/packages/Microsoft.Gaming.XboxGameBar/7.3.2607010/License . Debug/JIT packages rejected. Microsoft components are not standalone redistributions.
- Inno Setup is a builder dependency, used for this free non-commercial project; verify applicable license of installed compiler.
- Game assets/data and guide references remain third-party property. Credit does not grant rights. Do not include them in an original-source license. Online artwork can be disabled. Review permissions and comply with rights-holder requests.
- Do not distribute private signing keys, build folders, or private test data. Review final binary manifest, actual licenses, beta terms and game policies before external distribution.

## Suite UI dependency (0.1.14)

CustomTkinter 5.2.2 (MIT) and darkdetect 0.8.0 (BSD-3-Clause). Packaging collects their distribution metadata/license files. The unchanged legacy Roboto Regular and Medium fonts bundled by CustomTkinter are covered by Apache-2.0 (https://github.com/googlefonts/roboto-2); full text in Assistant/third_party/Roboto-LICENSE.txt and installed Licenses/Roboto-LICENSE.txt. The internal CustomTkinter shapes font is distributed as part of the MIT-licensed toolkit; see its collected MIT license. The build records exact font hashes and embedded copyright/license metadata in Licenses/CustomTkinter-Fonts-NOTICE.txt. Review that report for any conflicting or additional terms before public release; this is not independent authentication of upstream font binaries. See https://github.com/TomSchimansky/CustomTkinter and https://github.com/albertosottile/darkdetect.

- Font Awesome Free 6.7.2 SVG icons by Fonticons, Inc., CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Rasterized and recolored locally; original SVGs and attribution in Assistant/ui_icons. No fonts bundled from this set.
