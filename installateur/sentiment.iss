#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{8B05C041-9852-48DA-97E2-8AEEAA938901}
AppName=sentiment-app
AppVersion={#AppVersion}
AppPublisher=A. Larhlimi
DefaultDirName={localappdata}\Programs\sentiment-app
DefaultGroupName=sentiment-app
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64
OutputDir=Output
OutputBaseFilename=sentiment-app-{#AppVersion}-setup
UninstallDisplayName=sentiment-app
WizardStyle=modern
ChangesEnvironment=yes
CloseApplications=no
Uninstallable=yes
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "addtopath"; Description: "Ajouter le dossier de l'application au PATH de l'utilisateur"; GroupDescription: "Options supplémentaires :"; Flags: checkedonce

[Files]
Source: "build\app\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Analyser un avis"; Filename: "{sys}\cmd.exe"; Parameters: "/k ""{app}\sentiment.cmd"" --help"; WorkingDir: "{app}"
Name: "{group}\Désinstaller"; Filename: "{uninstallexe}"

[Code]
const
  EnvironmentKey = 'Environment';
  EnvironmentValue = 'Path';

function NormalizePathEntry(Value: string): string;
begin
  Result := Trim(Value);
  if (Length(Result) >= 2) and (Result[1] = '"') and
     (Result[Length(Result)] = '"') then
    Result := Copy(Result, 2, Length(Result) - 2);
end;

procedure UpdateUserPath(AddApplication: Boolean);
var
  ExistingPath, ApplicationPath, Entry, UpdatedPath: string;
  StartAt, SeparatorAt: Integer;
  Found, HasPathEntry, PathExists: Boolean;
begin
  ApplicationPath := ExpandConstant('{app}');
  PathExists := RegQueryStringValue(HKEY_CURRENT_USER, EnvironmentKey,
    EnvironmentValue, ExistingPath);
  if not PathExists then
    ExistingPath := '';

  UpdatedPath := '';
  Found := False;
  HasPathEntry := False;
  StartAt := 1;
  while (ExistingPath <> '') and (StartAt <= Length(ExistingPath) + 1) do
  begin
    SeparatorAt := Pos(';', Copy(ExistingPath, StartAt,
      Length(ExistingPath) - StartAt + 1));
    if SeparatorAt = 0 then
    begin
      Entry := Copy(ExistingPath, StartAt,
        Length(ExistingPath) - StartAt + 1);
      StartAt := Length(ExistingPath) + 2;
    end
    else
    begin
      Entry := Copy(ExistingPath, StartAt, SeparatorAt - 1);
      StartAt := StartAt + SeparatorAt;
    end;

    if CompareText(NormalizePathEntry(Entry), ApplicationPath) = 0 then
      Found := True
    else
    begin
      if HasPathEntry then
        UpdatedPath := UpdatedPath + ';';
      UpdatedPath := UpdatedPath + Entry;
      HasPathEntry := True;
    end;
  end;

  if AddApplication and not Found then
  begin
    if HasPathEntry then
      UpdatedPath := UpdatedPath + ';';
    UpdatedPath := UpdatedPath + ApplicationPath;
    HasPathEntry := True;
  end;

  if HasPathEntry then
  begin
    if not RegWriteExpandStringValue(HKEY_CURRENT_USER, EnvironmentKey,
      EnvironmentValue, UpdatedPath) then
    begin
      if AddApplication then
        RaiseException('Impossible de mettre à jour le PATH de l''utilisateur.')
      else
        MsgBox('Impossible de retirer le dossier de sentiment-app du PATH. Vous pouvez le supprimer manuellement.',
          mbError, MB_OK);
    end;
  end
  else if PathExists and Found and not RegDeleteValue(HKEY_CURRENT_USER,
    EnvironmentKey, EnvironmentValue) then
    MsgBox('Impossible de retirer le PATH de sentiment-app. Vous pouvez le supprimer manuellement.',
      mbError, MB_OK);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('addtopath') then
    UpdateUserPath(True);
end;

function InitializeUninstall(): Boolean;
begin
  UpdateUserPath(False);
  Result := True;
end;
