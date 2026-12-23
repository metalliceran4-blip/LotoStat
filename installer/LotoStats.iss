; Installateur LotoStats -> C:\Program Files\LotoStats
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{8D2B6E4A-5F1C-4C7A-9B63-4A1E0F7D2C11}
AppName=LotoStats
AppVersion={#AppVersion}
AppVerName=LotoStats {#AppVersion}
AppPublisher=LotoStats
DefaultDirName={autopf}\LotoStats
DefaultGroupName=LotoStats
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=Output
OutputBaseFilename=LotoStats-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
UninstallDisplayIcon={app}\LotoStats.exe
SetupIconFile=..\assets\lotostats.ico

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Creer un raccourci sur le Bureau"; GroupDescription: "Raccourcis :"

[Files]
Source: "..\dist\LotoStats.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\LotoStats"; Filename: "{app}\LotoStats.exe"
Name: "{autodesktop}\LotoStats"; Filename: "{app}\LotoStats.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\LotoStats.exe"; Description: "Lancer LotoStats"; Flags: nowait postinstall
