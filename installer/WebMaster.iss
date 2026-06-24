; Inno Setup script for WebMaster
; -----------------------------------------------------------------------------
; Produces a Windows installer (WebMaster-Setup.exe) that installs WebMaster,
; adds Start Menu + optional desktop shortcuts, and registers an uninstaller.
;
; Prerequisites:
;   1. Build the app first:   build_exe.bat   (creates dist\WebMaster.exe)
;   2. Install Inno Setup:    https://jrsoftware.org/isdl.php
;   3. Compile:               iscc installer\WebMaster.iss
;      (or open this file in the Inno Setup Compiler and press Build)
;
; Output: installer\Output\WebMaster-Setup.exe
; -----------------------------------------------------------------------------

#define MyAppName "WebMaster"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "WebMaster"
#define MyAppExeName "WebMaster.exe"

[Setup]
AppId={{B7E2C1A4-9F3D-4E6B-8A21-CA5D3F7E0A11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputBaseFilename=WebMaster-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Per-user install needs no admin rights; use "admin" for all-users.
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
; The single-file executable produced by PyInstaller.
Source: "..\dist\WebMaster.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
