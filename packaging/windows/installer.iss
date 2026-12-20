; Inno Setup script: packs the PyInstaller folder into ClipsTwitch-Setup.exe.
; Built by build.ps1:  ISCC.exe /DAppVersion=0.1.0 installer.iss
;
; Installs for the current user only (no administrator rights needed), into
; %LOCALAPPDATA%\Programs\ClipsTwitch. The user's projects and AI models live in
; %LOCALAPPDATA%\ClipsTwitch and are kept when the application is uninstalled.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

#define AppName "ClipsTwitch"
#define AppExeName "ClipsTwitch.exe"

[Setup]
AppId={{6A0C3E52-8D0B-4F0E-9B53-2B1C7C1D9A41}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=papy_grant
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
OutputBaseFilename=ClipsTwitch-Setup
SetupIconFile=clipstwitch.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/normal
SolidCompression=no
DiskSpanning=no
WizardStyle=modern

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "output\dist\ClipsTwitch\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
