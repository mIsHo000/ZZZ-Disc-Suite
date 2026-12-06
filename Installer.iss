#ifndef StageDir
  #define StageDir "Build\Stage"
#endif
#ifndef OutputDir
  #define OutputDir "Release"
#endif
[Setup]
AppId=ZZZDiscSuiteBeta
AppName=ZZZ Disc Suite (Beta)
AppVersion=0.1.3
AppPublisher=ZZZ Disc Suite
DefaultDirName={localappdata}\ZZZDiscSuite\App
DisableDirPage=yes
DefaultGroupName=ZZZ Disc Suite
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0.19041
OutputDir={#OutputDir}
OutputBaseFilename=ZZZ_Disc_Suite_Beta_0.1.3_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
LicenseFile=BETA_TERMS.txt
UninstallDisplayIcon={app}\ZZZDiscSuite.exe
CloseApplications=yes
[InstallDelete]
; Replace only staged widget artifacts; do not touch Data or registered packages.
Type: filesandordirs; Name: "{app}\GameBar\Dependencies"
Type: files; Name: "{app}\GameBar\DiscWidget.msix"
Type: files; Name: "{app}\GameBar\DiscWidget.appx"
[Files]
Source: "{#StageDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\ZZZ Disc Suite"; Filename: "{app}\ZZZDiscSuite.exe"; WorkingDir: "{app}"
Name: "{group}\Readme"; Filename: "{app}\Readme.txt"
Name: "{autodesktop}\ZZZ Disc Suite"; Filename: "{app}\ZZZDiscSuite.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Run]
Filename: "{app}\ZZZDiscSuite.exe"; Description: "Launch ZZZ Disc Suite"; Flags: nowait postinstall skipifsilent
