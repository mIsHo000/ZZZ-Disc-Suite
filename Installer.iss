#ifndef StageDir
  #define StageDir "Build\Stage"
#endif
#ifndef OutputDir
  #define OutputDir "Release"
#endif
[Setup]
AppId=ZZZDiscSuiteBeta
AppName=ZZZ Disc Suite (Beta)
AppVersion=0.1.14
AppPublisher=ZZZ Disc Suite
DefaultDirName={localappdata}\ZZZDiscSuite\App
DisableDirPage=yes
DefaultGroupName=ZZZ Disc Suite
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0.19041
OutputDir={#OutputDir}
OutputBaseFilename=ZZZ_Disc_Suite_Beta_0.1.14_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=Assistant\app_icon.ico
LicenseFile=BETA_TERMS.txt
UninstallDisplayIcon={app}\ZZZDiscSuite.exe
CloseApplications=yes
[InstallDelete]
; Remove obsolete bundled OCR and optional FFmpeg video plugin from previous Suite installs.
Type: filesandordirs; Name: "{app}\OCR"
Type: files; Name: "{app}\_internal\cv2\opencv_videoio_ffmpeg*.dll"
; Replace only staged widget artifacts; do not touch Data or registered packages.
Type: filesandordirs; Name: "{app}\GameBar\Dependencies"
Type: files; Name: "{app}\GameBar\DiscWidget.msix"
Type: files; Name: "{app}\GameBar\DiscWidget.appx"
[Files]
Source: "{#StageDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#StageDir}\_internal\app_icon.ico"; DestDir: "{localappdata}\ZZZDiscSuite\Data\Appearance"; DestName: "app.ico"; Flags: onlyifdoesntexist uninsneveruninstall
[Icons]
Name: "{group}\ZZZ Disc Suite"; Filename: "{app}\ZZZDiscSuite.exe"; WorkingDir: "{app}"; IconFilename: "{localappdata}\ZZZDiscSuite\Data\Appearance\app.ico"; AppUserModelID: "ZZZDiscSuite.Beta"
Name: "{group}\Readme"; Filename: "{app}\Readme.txt"
Name: "{autodesktop}\ZZZ Disc Suite"; Filename: "{app}\ZZZDiscSuite.exe"; WorkingDir: "{app}"; IconFilename: "{localappdata}\ZZZDiscSuite\Data\Appearance\app.ico"; AppUserModelID: "ZZZDiscSuite.Beta"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Run]
Filename: "https://github.com/tesseract-ocr/tesseract/releases/download/5.5.3/tesseract-ocr-w64-setup-5.5.3.20260724.exe"; Description: "Download Tesseract OCR 5.5.3 x64 (required only for Smart Auto)"; Flags: shellexec postinstall skipifsilent unchecked
Filename: "{app}\ZZZDiscSuite.exe"; Description: "Launch ZZZ Disc Suite"; Flags: nowait postinstall skipifsilent
