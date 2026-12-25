; Run with: ISCC /DVersion=0.1.0 packaging\installer.iss, after PyInstaller.
#ifndef Version
  #error Give the version with /DVersion=
#endif

[Setup]
AppId={{B0C6B0B5-6E0E-4B7E-9C0A-7D1B7F2E4A35}
AppName=m4a-music-sync
AppVersion={#Version}
AppPublisher=rodbv
AppPublisherURL=https://github.com/rodbv/m4a-music-sync
; Only for the current user, so Windows asks for no administrator password.
PrivilegesRequired=lowest
DefaultDirName={autopf}\m4a-music-sync
DisableProgramGroupPage=yes
DisableDirPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SourceDir=..
OutputDir=dist
OutputBaseFilename=m4a-music-sync-{#Version}-setup
SetupIconFile=packaging\icon.ico
UninstallDisplayIcon={app}\m4a-music-sync.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"

[InstallDelete]
; Files of the last version that the new one does not have.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\m4a-music-sync\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\m4a-music-sync"; Filename: "{app}\m4a-music-sync.exe"
Name: "{autodesktop}\m4a-music-sync"; Filename: "{app}\m4a-music-sync.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\m4a-music-sync.exe"; Description: "{cm:LaunchProgram,m4a-music-sync}"; Flags: nowait postinstall skipifsilent
; An update from the app asks nothing, so the app must open again by itself.
Filename: "{app}\m4a-music-sync.exe"; Flags: nowait; Check: MustRelaunch

[Code]
// The files of an open app cannot be replaced. packaging\start.py creates this mutex.
function InitializeSetup: Boolean;
var
  Seconds: Integer;
begin
  Result := True;
  Seconds := 0;
  while Result and CheckForMutexes('m4a-music-sync-open') do
    if WizardSilent then
    begin
      Sleep(1000);
      Seconds := Seconds + 1;
      Result := Seconds < 60;
    end
    else
      Result := MsgBox('Feche o m4a-music-sync e aperte OK.', mbInformation, MB_OKCANCEL) = IDOK;
end;

function MustRelaunch: Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|0}') = '1';
end;
