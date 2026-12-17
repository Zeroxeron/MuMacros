#ifndef AppVersion
  #define AppVersion "0.6.1"
#endif

#define AppName "MuMacros"
#define AppExeName "MuMacros.exe"

[Setup]
AppId={{1F2D3471-8C7A-4E0C-9C12-56B2DA4B0E71}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=MuMacros
SetupIconFile=..\icon.ico
DefaultDirName={localappdata}\Programs\MuMacros
DefaultGroupName=MuMacros
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=artifacts
OutputBaseFilename=MuMacros-Setup
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\{#AppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "dist\main.dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\macros"
Name: "{app}\screenshots"
Name: "{app}\updates"

[Icons]
Name: "{autoprograms}\MuMacros"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\icon.ico"
Name: "{autodesktop}\MuMacros"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch MuMacros"; Flags: nowait postinstall skipifsilent
