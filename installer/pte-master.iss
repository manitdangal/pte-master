; PTE Master installer. Build:  ISCC.exe /DAppVersion=1.1.3 installer\pte-master.iss
; Installs for the current user (no admin), then runs setup_models.ps1, which checks the PC and downloads
; the right speech models, voices, private Python and the local AI examiner.
#ifndef AppVersion
  #define AppVersion "1.1.3"
#endif
#define Src ".."

[Setup]
AppId={{6C4F7E2A-5B1D-4C55-9C2E-PTEMASTER001}
AppName=PTE Master
AppVersion={#AppVersion}
AppVerName=PTE Master {#AppVersion}
AppPublisher=PTE Master (open source)
AppPublisherURL=https://github.com/manitdangal/pte-master
AppUpdatesURL=https://github.com/manitdangal/pte-master/releases
DefaultDirName={localappdata}\Programs\PTE Master
DefaultGroupName=PTE Master
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#Src}\dist
OutputBaseFilename=PTE-Master-Setup-{#AppVersion}
SetupIconFile={#Src}\app\icon.ico
UninstallDisplayIcon={app}\app\icon.ico
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
RestartApplications=no
LicenseFile={#Src}\LICENSE

[Messages]
WelcomeLabel2=This will install PTE Master {#AppVersion} on your computer.%n%nAfter the files are copied, a setup window checks your computer and downloads the speech checker, voices and the local AI examiner that suit it (about 3-8 GB, one time only). Keep the internet on.%n%nIf you already have PTE Master, your progress is kept.

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "{#Src}\backend\*.py"; DestDir: "{app}\backend"; Flags: ignoreversion
Source: "{#Src}\web\*"; DestDir: "{app}\web"; Flags: ignoreversion recursesubdirs
Source: "{#Src}\content\bank.json"; DestDir: "{app}\content"; Flags: ignoreversion
Source: "{#Src}\content\plan.json"; DestDir: "{app}\content"; Flags: ignoreversion
Source: "{#Src}\content\guide.json"; DestDir: "{app}\content"; Flags: ignoreversion
Source: "{#Src}\content\images\*"; DestDir: "{app}\content\images"; Flags: ignoreversion recursesubdirs
Source: "{#Src}\content\audio\*"; DestDir: "{app}\content\audio"; Flags: ignoreversion recursesubdirs
Source: "{#Src}\app\main.js"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "{#Src}\app\package.json"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "{#Src}\app\icon.png"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "{#Src}\app\icon.ico"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "{#Src}\app\node_modules\electron\dist\*"; DestDir: "{app}\electron"; Flags: ignoreversion recursesubdirs
Source: "{#Src}\installer\setup_models.ps1"; DestDir: "{app}\installer"; Flags: ignoreversion
Source: "{#Src}\requirements-runtime.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Src}\VERSION"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Src}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Src}\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Src}\docs\PTE Master Study Book.pdf"; DestDir: "{app}\docs"; Flags: ignoreversion

[Dirs]
Name: "{app}\data"
Name: "{app}\data\recordings"

[Icons]
Name: "{autodesktop}\PTE Master"; Filename: "{app}\electron\electron.exe"; Parameters: """{app}\app"""; WorkingDir: "{app}\app"; IconFilename: "{app}\app\icon.ico"; Tasks: desktopicon
Name: "{group}\PTE Master"; Filename: "{app}\electron\electron.exe"; Parameters: """{app}\app"""; WorkingDir: "{app}\app"; IconFilename: "{app}\app\icon.ico"
Name: "{group}\PTE Master Study Book (PDF)"; Filename: "{app}\docs\PTE Master Study Book.pdf"
Name: "{group}\PTE Master - repair or re-download models"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\installer\setup_models.ps1"""; IconFilename: "{app}\app\icon.ico"
Name: "{group}\Uninstall PTE Master"; Filename: "{uninstallexe}"

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\installer\setup_models.ps1"""; StatusMsg: "Checking your computer and downloading the models it needs (keep the setup window open)..."; Flags: waituntilterminated; Check: not WizardSilent
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\installer\setup_models.ps1"" -Quiet"; Flags: waituntilterminated runhidden; Check: WizardSilent
Filename: "{app}\electron\electron.exe"; Parameters: """{app}\app"""; WorkingDir: "{app}\app"; Description: "Open PTE Master now"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\models"
Type: filesandordirs; Name: "{app}\backend\__pycache__"
Type: files; Name: "{app}\config.json"
