[CmdletBinding()]
param(
    [string]$Roue,
    [string]$PythonVersion,
    [switch]$SansCompilation
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Write-Step([string]$Message) {
    Write-Host "`n== $Message ==" -ForegroundColor Cyan
}

function Invoke-Checked([string]$Executable, [string[]]$Arguments, [string]$Failure) {
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Failure (code de sortie $LASTEXITCODE)."
    }
}

function Get-WheelMetadata([string]$Path) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [System.IO.Compression.ZipFile]::OpenRead($Path)
    try {
        $metadataEntry = $archive.Entries |
            Where-Object { $_.FullName -match '^[^/]+\.dist-info/METADATA$' } |
            Select-Object -First 1
        if ($null -eq $metadataEntry) {
            throw "Aucun fichier METADATA trouvé dans la roue : $Path"
        }

        $reader = New-Object System.IO.StreamReader($metadataEntry.Open())
        try {
            $metadata = $reader.ReadToEnd()
        }
        finally {
            $reader.Dispose()
        }
    }
    finally {
        $archive.Dispose()
    }

    $name = [regex]::Match($metadata, '(?m)^Name:\s*(.+)$').Groups[1].Value.Trim()
    $version = [regex]::Match($metadata, '(?m)^Version:\s*(.+)$').Groups[1].Value.Trim()
    if ($name -ne 'sentiment_app') {
        throw "La roue doit déclarer Name: sentiment_app (nom trouvé : '$name')."
    }
    if ($version -notmatch '^\d+\.\d+\.\d+(?:[.-][0-9A-Za-z.-]+)?$') {
        throw "Version de roue absente ou non prise en charge : '$version'."
    }

    return $version
}

function Invoke-Sentiment([string]$Launcher, [string[]]$Arguments) {
    $output = @(& $Launcher @Arguments 2>&1)
    $exitCode = $LASTEXITCODE
    return [PSCustomObject]@{
        Output = ($output | ForEach-Object { "$_" }) -join "`n"
        ExitCode = $exitCode
    }
}

$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$buildRoot = Join-Path $PSScriptRoot 'build'
$appRoot = Join-Path $buildRoot 'app'
$pythonRoot = Join-Path $appRoot 'python'
$constraintsPath = Join-Path $buildRoot 'constraints.txt'
$temporaryRoot = Join-Path $buildRoot 'download'

Write-Step 'Vérifications'
$pythonCommand = Get-Command python -ErrorAction Stop
$pythonExecutable = $pythonCommand.Source
$activePython = (& $pythonExecutable -c 'import sys; print(".".join(map(str, sys.version_info[:3])))').Trim()
if ($LASTEXITCODE -ne 0) {
    throw "Impossible d'exécuter le Python actif : $pythonExecutable"
}
if ([string]::IsNullOrWhiteSpace($PythonVersion)) {
    $PythonVersion = $activePython
}
if ($PythonVersion -notmatch '^\d+\.\d+\.\d+$') {
    throw "PythonVersion doit avoir le format X.Y.Z (valeur reçue : '$PythonVersion')."
}

if ([string]::IsNullOrWhiteSpace($Roue)) {
    $distRoot = Join-Path $repositoryRoot 'dist'
    $wheel = Get-ChildItem -LiteralPath $distRoot -Filter 'sentiment_app-*.whl' -File -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    if ($null -eq $wheel) {
        throw "Aucune roue sentiment_app-*.whl trouvée dans '$distRoot'. Construisez d'abord la roue."
    }
    $wheelPath = $wheel.FullName
}
else {
    $wheelPath = $Roue
    if (-not [System.IO.Path]::IsPathRooted($wheelPath)) {
        $wheelPath = Join-Path $repositoryRoot $wheelPath
    }
    $wheelPath = (Resolve-Path -LiteralPath $wheelPath).Path
}
if (-not (Test-Path -LiteralPath $wheelPath -PathType Leaf)) {
    throw "Roue introuvable : $wheelPath"
}

$appVersion = Get-WheelMetadata $wheelPath
$versionParts = $PythonVersion.Split('.')
$pythonMajorMinor = "$($versionParts[0]).$($versionParts[1])"
$pythonAbi = "cp$($versionParts[0])$($versionParts[1])"
$pythonArchiveName = "python-$PythonVersion-embed-amd64.zip"
$pythonUrl = "https://www.python.org/ftp/python/$PythonVersion/$pythonArchiveName"

Write-Host "roue   : $([System.IO.Path]::GetFileName($wheelPath))"
Write-Host "version: $appVersion"
Write-Host "python actif : $activePython ($pythonExecutable)"
Write-Host "python embarqué : $PythonVersion"

$freezeLines = @(& $pythonExecutable -m pip freeze)
if ($LASTEXITCODE -ne 0) {
    throw 'La lecture de pip freeze a échoué. Vérifiez le Python actif et pip.'
}
$pins = @()
foreach ($line in $freezeLines) {
    if ($line -match '^\s*([A-Za-z0-9][A-Za-z0-9._-]*)==([^;\s]+)\s*$') {
        $pins += "$($Matches[1])==$($Matches[2])"
    }
    elseif (-not [string]::IsNullOrWhiteSpace($line) -and $line -notmatch '^\s*#') {
        Write-Warning "Contrainte non épinglée ignorée : $line"
    }
}
if ($pins.Count -eq 0) {
    throw 'pip freeze ne contient aucune version épinglée utilisable.'
}

$innoCompiler = $null
if (-not $SansCompilation) {
    $innoCommand = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($null -ne $innoCommand) {
        $innoCompiler = $innoCommand.Source
    }
    else {
        $innoCandidates = @(
            (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
            (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe')
        )
        $innoCompiler = $innoCandidates |
            Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
            Select-Object -First 1
        if ($null -eq $innoCompiler) {
            throw 'Inno Setup est introuvable. Installez-le avec winget install JRSoftware.InnoSetup.'
        }
    }
}

Write-Step 'Python embarqué'
if (Test-Path -LiteralPath $appRoot) {
    Remove-Item -LiteralPath $appRoot -Recurse -Force
}
New-Item -ItemType Directory -Path $pythonRoot -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $pythonRoot 'Lib\site-packages') -Force | Out-Null
New-Item -ItemType Directory -Path $temporaryRoot -Force | Out-Null

$pythonArchive = Join-Path $temporaryRoot $pythonArchiveName
Write-Host "Téléchargement : $pythonUrl"
Invoke-WebRequest -Uri $pythonUrl -OutFile $pythonArchive -UseBasicParsing
Expand-Archive -LiteralPath $pythonArchive -DestinationPath $pythonRoot -Force

$pythonPth = Join-Path $pythonRoot "python$($versionParts[0])$($versionParts[1])._pth"
if (-not (Test-Path -LiteralPath $pythonPth -PathType Leaf)) {
    throw "Fichier _pth introuvable dans l'archive Python : $pythonPth"
}
@(
    "python$($versionParts[0])$($versionParts[1]).zip"
    '.'
    'Lib\site-packages'
    'import site'
) | Set-Content -LiteralPath $pythonPth -Encoding ASCII
Write-Host "OK  python$($versionParts[0])$($versionParts[1])._pth : python$($versionParts[0])$($versionParts[1]).zip ; . ; Lib\site-packages"

Write-Step 'Installation de la roue et des dépendances'
$bootstrapPath = Join-Path $temporaryRoot 'get-pip.py'
Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile $bootstrapPath -UseBasicParsing
$embeddedPython = Join-Path $pythonRoot 'python.exe'
Invoke-Checked $embeddedPython @('-s', $bootstrapPath, '--disable-pip-version-check') 'Installation de pip dans Python embarqué échouée'

$pins | Set-Content -LiteralPath $constraintsPath -Encoding ASCII
$pipArguments = @(
    '-s', '-m', 'pip', 'install',
    '--disable-pip-version-check',
    '--no-warn-script-location',
    '--target', (Join-Path $pythonRoot 'Lib\site-packages'),
    '--platform', 'win_amd64',
    '--python-version', $pythonMajorMinor,
    '--implementation', 'cp',
    '--abi', $pythonAbi,
    '--only-binary=:all:',
    '--constraint', $constraintsPath,
    $wheelPath
)
Invoke-Checked $embeddedPython $pipArguments 'Installation de la roue ou des dépendances échouée'

$sourceLauncher = Join-Path $PSScriptRoot 'sentiment.cmd'
$entryPoint = Join-Path $pythonRoot 'Scripts\sentiment-script.py'
if (-not (Test-Path -LiteralPath $entryPoint -PathType Leaf)) {
    throw "Le point d'entrée 'sentiment' n'a pas été créé par la roue. Vérifiez ses console_scripts."
}
Copy-Item -LiteralPath $sourceLauncher -Destination $appRoot
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'LISEZMOI.txt') -Destination $appRoot

Write-Step 'Vérification de la commande installée'
$launcher = Join-Path $appRoot 'sentiment.cmd'
$versionResult = Invoke-Sentiment $launcher @('--version')
if ($versionResult.ExitCode -ne 0 -or $versionResult.Output -notmatch "(?m)^sentiment\s+$([regex]::Escape($appVersion))\s*$") {
    throw "Vérification de --version échouée (code $($versionResult.ExitCode)) :`n$($versionResult.Output)"
}
Write-Host "OK  $($versionResult.Output.Trim())"

$positiveResult = Invoke-Sentiment $launcher @('Livraison rapide, très satisfait')
if ($positiveResult.ExitCode -ne 0 -or $positiveResult.Output -notmatch '(?i)^positive\s+\(confiance\s+') {
    throw "Vérification de la prédiction positive échouée (code $($positiveResult.ExitCode)) :`n$($positiveResult.Output)"
}
Write-Host "OK  $($positiveResult.Output.Trim())"

$jsonResult = Invoke-Sentiment $launcher @('--json', 'Colis abîmé, service client injoignable')
if ($jsonResult.ExitCode -ne 0) {
    throw "Vérification JSON échouée (code $($jsonResult.ExitCode)) :`n$($jsonResult.Output)"
}
try {
    $jsonPrediction = $jsonResult.Output | ConvertFrom-Json
}
catch {
    throw "La commande --json n'a pas renvoyé un JSON valide :`n$($jsonResult.Output)"
}
if ($jsonPrediction.label -ne 'negative') {
    throw "La vérification JSON attendait le label negative, reçu : '$($jsonPrediction.label)'."
}
Write-Host "OK  JSON label=$($jsonPrediction.label)"

$emptyResult = Invoke-Sentiment $launcher @(' ')
if ($emptyResult.ExitCode -ne 2 -or $emptyResult.Output -notmatch '(?i)texte vide') {
    throw "Vérification du texte vide échouée (code $($emptyResult.ExitCode)) :`n$($emptyResult.Output)"
}
Write-Host 'OK  texte vide refusé avec le code 2'

$appSize = [Math]::Round(((Get-ChildItem -LiteralPath $appRoot -Recurse -File |
    Measure-Object -Property Length -Sum).Sum / 1MB), 1)
Write-Host "Taille de build\app : $appSize Mo"

if (-not $SansCompilation) {
    Write-Step 'Compilation Inno Setup'
    Invoke-Checked $innoCompiler @("/DAppVersion=$appVersion", (Join-Path $PSScriptRoot 'sentiment.iss')) 'Compilation Inno Setup échouée'
    $installer = Join-Path $PSScriptRoot "Output\sentiment-app-$appVersion-setup.exe"
    if (-not (Test-Path -LiteralPath $installer -PathType Leaf)) {
        throw "Compilation terminée, mais installateur absent : $installer"
    }
    Write-Host "Installateur : $installer" -ForegroundColor Green
}
else {
    Write-Host "Préparation terminée sans compilation : $appRoot" -ForegroundColor Green
}
