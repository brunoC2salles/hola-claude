[Setup]
AppName=Hola Claude
AppVersion=0.1
DefaultDirName={localappdata}\HolaClaude
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir=.
OutputBaseFilename=HolaClaude-Windows-Setup

[Files]
Source: "dist\HolaClaude\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userprograms}\Hola Claude"; Filename: "{app}\HolaClaude.exe"
Name: "{userstartup}\Hola Claude"; Filename: "{app}\HolaClaude.exe"

[Run]
Filename: "{app}\HolaClaude.exe"; Description: "Abrir Hola Claude"; Flags: nowait postinstall skipifsilent
