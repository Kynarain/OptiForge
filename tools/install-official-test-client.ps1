# Installs an OptiForge test client for Minecraft 26.3 into the official launcher folder.
#
# Output: <launcher>/versions/26.3-Forge-pretest/ with the Forge 26.3-66.1.9 profile, OptiForge in mods/ and OptiFine
# in optiforge/, plus every library the profile lists (Forge's client jar has no download URL, so it is copied from the
# rig). A matching launcher_profiles.json entry is added so the official launcher shows the version.
#
# Usage:
#   pwsh -File tools/install-official-263.ps1 [-Version 1.0.5]

[CmdletBinding()]
param(
    [string]$Version = '1.0.5',
    [string]$Rig = 'I:\mods\optifineoforge-test',
    [string]$Launcher = 'C:\Users\kynar\AppData\Roaming\.minecraft',
    [string]$JavaHome = 'I:\mods\OptiForge\build\jdk25',
    [string]$VersionId = "$Minecraft-Forge-pretest",
    [string]$Minecraft = '26.3',
    [string]$Forge = '66.1.9',
    [string]$OptiFine = 'downloads\optifine\preview_OptiFine_26.3_HD_U_K3_pre1.jar'
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$repo = Split-Path -Parent $PSScriptRoot
$forgeTag = "$Minecraft-$Forge"
$rigProfile = Join-Path $Rig "versions\$Minecraft-$Forge\$Minecraft-$Forge.json"
$optifineJar = Join-Path $Rig $OptiFine
$optiforgeJar = Join-Path $repo "dist\cf\OptiForge-Reforged-$Version+mc$Minecraft.jar"

foreach ($required in @($rigProfile, $optifineJar, $optiforgeJar)) {
    if (-not (Test-Path $required)) { throw "missing: $required" }
}

$target = Join-Path $Launcher "versions\$VersionId"
New-Item -ItemType Directory -Force -Path $target | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $target 'mods') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $target 'optiforge') | Out-Null

# --- profile json: same Forge profile, new id so the launcher lists it as its own version ---
$profile = Get-Content $rigProfile -Raw | ConvertFrom-Json
$profile.id = $VersionId
if (-not $profile.javaVersion) {
    $profile | Add-Member -NotePropertyName javaVersion -NotePropertyValue ([pscustomobject]@{ component = 'java-runtime-delta'; majorVersion = 25 }) -Force
} else {
    $profile.javaVersion.majorVersion = 25
}
($profile | ConvertTo-Json -Depth 40) | Set-Content -Encoding UTF8 (Join-Path $target "$VersionId.json")

# --- the mod jar and OptiFine ---
Copy-Item $optiforgeJar (Join-Path $target "mods\OptiForge-Reforged-$Version+mc$Minecraft.jar") -Force
Copy-Item $optifineJar (Join-Path $target ("optiforge\" + (Split-Path -Leaf $optifineJar))) -Force

# --- every library the profile lists: copy from the rig, download when a URL exists and the file is absent ---
$libraries = Join-Path $Launcher 'libraries'
$copied = 0
$downloaded = 0
foreach ($library in @($profile.libraries)) {
    $artifact = $library.downloads.artifact
    if (-not $artifact -or -not $artifact.path) { continue }
    $dest = Join-Path $libraries ($artifact.path -replace '/', '\')
    if (Test-Path $dest) { continue }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
    $source = Join-Path $Rig ("libraries\" + ($artifact.path -replace '/', '\'))
    if (Test-Path $source) {
        Copy-Item $source $dest -Force
        $copied++
    } elseif ($artifact.url) {
        try { Invoke-WebRequest $artifact.url -OutFile $dest -TimeoutSec 180; $downloaded++ } catch { Write-Host "  download failed: $($artifact.path)" }
    } else {
        Write-Host "  missing with no url: $($artifact.path)"
    }
}

# --- launcher profile entry ---
$profilesPath = Join-Path $Launcher 'launcher_profiles.json'
$launcherProfiles = Get-Content $profilesPath -Raw | ConvertFrom-Json
$entryId = "optiforge-test-$Minecraft"
$javaExe = Join-Path $JavaHome 'bin\javaw.exe'
$entry = [pscustomobject]@{
    created         = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ss.fffzzz')
    gameDir         = $target
    icon            = 'Grass'
    javaArgs        = ''
    javaDir         = $javaExe
    lastUsed        = '1970-01-01T08:00:00+08:00'
    lastVersionId   = $VersionId
    name            = "OptiForge $Minecraft (Forge $Forge, OptiFine pretest)"
    type            = 'custom'
}
$launcherProfiles.profiles | Add-Member -NotePropertyName $entryId -NotePropertyValue $entry -Force
Copy-Item $profilesPath "$profilesPath.optiforge-backup-263" -Force
($launcherProfiles | ConvertTo-Json -Depth 30) | Set-Content -Encoding UTF8 $profilesPath

Write-Host "installed: $target"
Write-Host "  libraries copied from rig: $copied, downloaded: $downloaded"
Write-Host "  mods     : $((Get-ChildItem (Join-Path $target 'mods')).Name -join ', ')"
Write-Host "  optiforge: $((Get-ChildItem (Join-Path $target 'optiforge')).Name -join ', ')"
Write-Host "  launcher profile: $entryId -> $VersionId (javaw: $javaExe)"
