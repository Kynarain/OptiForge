# Downloads the vanilla Minecraft libraries a rig needs for one version.
#
# A rig only has the libraries that earlier lines pulled in, so a brand-new Minecraft line (26.3) fails with
# "(missing library, skipped) ..." for authlib, netty, lwjgl 3.4.3 and friends. This reads the version json the
# Forge installer left in versions/<mc>/<mc>.json and fetches every artifact (plus the Windows natives classifiers)
# into <rig>/libraries, skipping files that already exist.
#
# Downloads run through Invoke-WebRequest rather than curl: spawning one child process per file hit the harness
# sandbox's process-creation limit ("Error: spawn EPERM") on a 120-file run, while in-process HTTP does not.
#
# Usage:
#   pwsh -File tools/fetch-mc-libraries.ps1 -Rig I:\mods\optifineoforge-test -Minecraft 26.3

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Rig,
    [Parameter(Mandatory = $true)][string]$Minecraft,
    [int]$MaxFiles = 0
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$jsonPath = Join-Path $Rig "versions\$Minecraft\$Minecraft.json"
if (-not (Test-Path $jsonPath)) { throw "missing version json: $jsonPath (run tools/rig-forge-install.ps1 first)" }
$meta = Get-Content $jsonPath -Raw | ConvertFrom-Json
$libraries = Join-Path $Rig 'libraries'
New-Item -ItemType Directory -Force -Path $libraries | Out-Null

$downloaded = 0
$skipped = 0
$failed = New-Object System.Collections.Generic.List[string]

function Save-Artifact([string]$relativePath, [string]$url) {
    if ($MaxFiles -gt 0 -and ($script:downloaded + $script:skipped) -ge $MaxFiles) { return }
    $target = Join-Path $libraries ($relativePath -replace '/', '\')
    if (Test-Path $target) { $script:skipped++; return }
    $parent = Split-Path -Parent $target
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        try {
            Invoke-WebRequest $url -OutFile $target -TimeoutSec 120 -ErrorAction Stop
            if ((Get-Item $target).Length -gt 1000) { $script:downloaded++; return }
        } catch {
            Start-Sleep -Milliseconds 400
        }
    }
    Remove-Item $target -Force -ErrorAction SilentlyContinue
    $script:failed.Add($relativePath)
}

foreach ($library in @($meta.libraries)) {
    $artifact = $library.downloads.artifact
    if ($artifact -and $artifact.path -and $artifact.url) {
        Save-Artifact $artifact.path $artifact.url
    }
    $classifiers = $library.downloads.classifiers
    if ($classifiers) {
        foreach ($name in @('natives-windows', 'natives-windows-arm64')) {
            $native = $classifiers.$name
            if ($native -and $native.path -and $native.url) {
                Save-Artifact $native.path $native.url
            }
        }
    }
}

Write-Host "libraries: downloaded $downloaded, already present $skipped, failed $($failed.Count)"
if ($failed.Count -gt 0) {
    Write-Host ("  failed: " + (($failed | Select-Object -First 8) -join ', '))
    exit 2
}
