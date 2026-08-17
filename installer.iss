; Comet Enhancer - Inno Setup script (compiled by build.ps1 -Installer)
; Produces dist\CometEnhancer-Setup-{version}.exe

#define AppName "Comet Enhancer"
#define AppVersion "0.11.5"
#define AppPublisher "Nic Keating"
#define AppExe "CometEnhancer.exe"

; Where the PyInstaller onedir lives. Defaults to dist\CometEnhancer, but build.ps1 overrides it
; with /DDistDir=... when dist\CometEnhancer is held by a stray directory handle (an Explorer
; window or a terminal sitting in the folder). PyInstaller's COLLECT calls shutil.rmtree on its
; own output dir, so a directory handle there is a hard build failure - WinError 32. Building to
; a temp distpath sidesteps it entirely. (2026-07-17)
#ifndef DistDir
  #define DistDir "dist\CometEnhancer"
#endif

[Setup]
AppId={{7E2A40C1-5B7C-4D5E-9A1B-CometEnhancer}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
; Refuse to install over a RUNNING instance. Until v0.11.3 the only protection was update.ps1's
; external Stop-Process guard, so the compiled installer had no self-defence at all - run it any
; other way (double-clicked from dist\, handed to someone else) and Inno would try to overwrite
; a locked exe and its DLLs. Under /VERYSILENT that fails with no useful message. app.py creates
; this exact named mutex at startup; the two names must stay in step.
AppMutex=CometEnhancer.SingleInstance.Mutex
OutputDir=dist
OutputBaseFilename=CometEnhancer-Setup-v{#AppVersion}
SetupIconFile=assets\app.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#AppExe}

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent
