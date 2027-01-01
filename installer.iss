[Setup]
AppName=Grand Larceny Southbound
AppVersion=1.0.0
DefaultDirName={autopf}\Grand Larceny Southbound
DefaultGroupName=Grand Larceny Southbound
OutputDir=installer_output
OutputBaseFilename=GrandLarcenySouthbound_Setup
SetupIconFile=assets\game_icon.ico
UninstallDisplayIcon={app}\game_icon.ico
Compression=lzma2
SolidCompression=yes

[Files]
Source: "dist\GrandLarcenySouthbound\*"; DestDir: "{app}"; Excludes: "\assets\*"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "dist\GrandLarcenySouthbound\assets\*"; DestDir: "{app}\assets"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "assets\game_icon.ico"; DestDir: "{app}"

[Icons]
Name: "{group}\Grand Larceny Southbound"; Filename: "{app}\GrandLarcenySouthbound.exe"; IconFilename: "{app}\game_icon.ico"
Name: "{autodesktop}\Grand Larceny Southbound"; Filename: "{app}\GrandLarcenySouthbound.exe"; IconFilename: "{app}\game_icon.ico"

[Run]
Filename: "{app}\GrandLarcenySouthbound.exe"; Description: "Play now"; Flags: nowait postinstall skipifsilent
