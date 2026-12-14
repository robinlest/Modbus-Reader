; Installer für Modbus Reader (Inno Setup 6)
; Wird von build.ps1 aufgerufen:  ISCC.exe /DAppVersion=1.0.0 installer\ModbusReader.iss
; Die Versionsnummer kommt aus modbus_reader/__init__.py.

#ifndef AppVersion
  #error AppVersion fehlt – bitte über build.ps1 bauen.
#endif

#define AppName      "Modbus Reader"
#define AppPublisher "Robin Lesting"
#define AppExe       "ModbusReader.exe"

[Setup]
; Die AppId nie ändern: daran erkennt Windows Updates derselben App.
AppId={{B2CD298C-78FD-4772-9224-24777C8397E2}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppCopyright=© 2026 {#AppPublisher}
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} Setup
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Standard: Installation für alle Benutzer (Programme-Ordner); im Dialog auch nur für mich möglich
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
OutputDir=..\dist\installer
OutputBaseFilename=ModbusReader-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
; Desktop-Verknüpfung ist vorausgewählt
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\ModbusReader\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

; Hinweis: Projekte, Profile und Einstellungen in Dokumente\ModbusReader bleiben beim Deinstallieren erhalten.
