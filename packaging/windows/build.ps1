<#
Builds ClipsTwitch-Setup.exe on Windows. GitHub Actions runs it for each version,
and it also works on a PC that has Python 3.12, Node.js and Inno Setup 6:

    powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1

Steps: interface (npm) -> Python environment -> FFmpeg -> PyInstaller -> Inno Setup.
Result: packaging\windows\output\ClipsTwitch-Setup.exe
#>
param(
    [string]$AppVersion = "0.0.0",
    [string]$FfmpegArchiveUrl = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
)

$ErrorActionPreference = "Stop"
$PackagingDir = $PSScriptRoot
$RepositoryRoot = Resolve-Path (Join-Path $PackagingDir "..\..")
$BuildVenvDir = Join-Path $PackagingDir "output\build-venv"
$FfmpegDir = Join-Path $PackagingDir "ffmpeg"

function Invoke-Step([string]$Title, [scriptblock]$Action) {
    Write-Host "`n=== $Title ===" -ForegroundColor Magenta
    & $Action
    if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { throw "Echec : $Title (code $LASTEXITCODE)" }
}

Invoke-Step "Interface (npm run build)" {
    Push-Location (Join-Path $RepositoryRoot "frontend")
    try { npm ci; if ($LASTEXITCODE -eq 0) { npm run build } } finally { Pop-Location }
}

Invoke-Step "Environnement Python" {
    if (-not (Test-Path $BuildVenvDir)) { python -m venv $BuildVenvDir }
    $Python = Join-Path $BuildVenvDir "Scripts\python.exe"
    & $Python -m pip install --upgrade pip
    & $Python -m pip install "$RepositoryRoot\backend[detection,transcription]" pyinstaller
}

Invoke-Step "FFmpeg" {
    if (Test-Path (Join-Path $FfmpegDir "ffmpeg.exe")) { Write-Host "Déjà présent."; return }
    $DownloadDir = Join-Path $PackagingDir "output\ffmpeg-download"
    New-Item -ItemType Directory -Force -Path $DownloadDir, $FfmpegDir | Out-Null
    $Archive = Join-Path $DownloadDir "ffmpeg.zip"
    Invoke-WebRequest -Uri $FfmpegArchiveUrl -OutFile $Archive
    Expand-Archive -Path $Archive -DestinationPath $DownloadDir -Force
    foreach ($Name in "ffmpeg.exe", "ffprobe.exe", "LICENSE.txt") {
        $Found = Get-ChildItem -Path $DownloadDir -Recurse -Filter $Name | Select-Object -First 1
        if (-not $Found) { throw "$Name introuvable dans l'archive FFmpeg" }
        Copy-Item $Found.FullName (Join-Path $FfmpegDir $Name)
    }
    Rename-Item (Join-Path $FfmpegDir "LICENSE.txt") "FFMPEG-LICENSE.txt"
}

Invoke-Step "PyInstaller" {
    $PyInstaller = Join-Path $BuildVenvDir "Scripts\pyinstaller.exe"
    & $PyInstaller (Join-Path $PackagingDir "clipstwitch.spec") --noconfirm `
        --distpath (Join-Path $PackagingDir "output\dist") `
        --workpath (Join-Path $PackagingDir "output\pyinstaller-work")
}

Invoke-Step "Installateur (Inno Setup)" {
    $Compiler = Get-Command iscc.exe -ErrorAction SilentlyContinue
    $CompilerPath = if ($Compiler) { $Compiler.Source } else { "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
    if (-not (Test-Path $CompilerPath)) { throw "Inno Setup 6 introuvable : installe-le (winget install JRSoftware.InnoSetup)." }
    & $CompilerPath "/DAppVersion=$AppVersion" (Join-Path $PackagingDir "installer.iss")
}

Write-Host "`nTerminé : $(Join-Path $PackagingDir 'output\ClipsTwitch-Setup.exe')" -ForegroundColor Green
