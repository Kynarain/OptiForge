"""Add Forge mod metadata to the artifacts so CurseForge can identify them as mods.

CurseForge rejected OptiForge-Reforged-1.2.0-mc26.3.jar with "failed processing, this could be caused due to obfuscated
code or corrupt files" and put it under manual review. The jar itself validates strictly (sizes, CRCs, class magic all
clean), but it carries no mod metadata at all: only META-INF/MANIFEST.MF, the ModLauncher service file and optiforge/.
A client-mod processor has nothing to identify, and an archive whose only large payload is a 1.9 MB mapping table looks
nothing like a mod.

So the artifacts get real metadata:
  * main + oldml (1.13+): META-INF/mods.toml
  * legacy + legacy17 (<=1.12.2): mcmod.info

The jar stays a transformation service (Forge excludes service jars from mod discovery), so this is metadata for tools
and users, not a behaviour change.
"""

from pathlib import Path

# ---------------- build.ps1 : mods.toml for the Java 17 artifact ----------------
path = Path(r"I:\mods\OptiForge\tools\build.ps1")
text = path.read_text(encoding="utf-8")

old = """& $jarTool --create --file $out --manifest $manifest -C $classes .
if ($LASTEXITCODE -ne 0) { throw "jar failed with exit code $LASTEXITCODE" }"""
new = """# Mod metadata: CurseForge's client-mod processor needs something to identify, and a jar with only a manifest and a
# service file reads as an opaque archive. The jar still declares ITransformationService, so Forge keeps treating it as a
# service rather than as a mod; this entry is metadata for CurseForge and for people unpacking the jar.
$meta = Join-Path $root 'build\\jar-meta'
Remove-Item $meta -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path (Join-Path $meta 'META-INF') | Out-Null
$modsToml = @"
modLoader="javafml"
loaderVersion="[1,)"
license="MPL 2.0"
issueTrackerURL="https://github.com/Kynarain/OptiForge/issues"

[[mods]]
modId="optiforge"
version="$Version"
displayName="OptiForge"
logoFile="optiforge/optiforge_icon.png"
description='''Loads OptiFine on Forge, including OptiFine builds that are marked "Forge N/A". Put your own OptiFine jar
into the optiforge/ folder and this mod delivers its patched classes to Forge. OptiFine is not included.'''

[[dependencies.optiforge]]
modId="forge"
mandatory=true
versionRange="[1,)"
ordering="NONE"
side="CLIENT"

[[dependencies.optiforge]]
modId="minecraft"
mandatory=true
versionRange="[1.13,)"
ordering="NONE"
side="CLIENT"
"@
[System.IO.File]::WriteAllText((Join-Path $meta 'META-INF\\mods.toml'), $modsToml, (New-Object System.Text.UTF8Encoding($false)))
& $jarTool --create --file $out --manifest $manifest -C $classes . -C $meta .
if ($LASTEXITCODE -ne 0) { throw "jar failed with exit code $LASTEXITCODE" }"""
if old not in text:
    raise SystemExit("build.ps1 jar anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")

# ---------------- build-oldml.ps1 : mods.toml ----------------
path = Path(r"I:\mods\OptiForge\tools\build-oldml.ps1")
text = path.read_text(encoding="utf-8")
old = """& $jarTool --create --file $jar --manifest $manifest -C $classes ."""
new = """# Mod metadata so CurseForge can identify the file (see tools/build.ps1 for the reasoning). 1.13-1.16.5 also reads
# mods.toml; the jar keeps its service declaration, so Forge still treats it as a transformation service.
$meta = Join-Path $root 'build\\jar-meta-oldml'
Remove-Item $meta -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path (Join-Path $meta 'META-INF') | Out-Null
$modsToml = @"
modLoader="javafml"
loaderVersion="[1,)"
license="MPL 2.0"
issueTrackerURL="https://github.com/Kynarain/OptiForge/issues"

[[mods]]
modId="optiforge"
version="$Version"
displayName="OptiForge"
logoFile="optiforge/optiforge_icon.png"
description='''Loads OptiFine on Forge, including OptiFine builds that are marked "Forge N/A". Put your own OptiFine jar
into the optiforge/ folder and this mod delivers its patched classes to Forge. OptiFine is not included.'''

[[dependencies.optiforge]]
modId="forge"
mandatory=true
versionRange="[1,)"
ordering="NONE"
side="CLIENT"

[[dependencies.optiforge]]
modId="minecraft"
mandatory=true
versionRange="[1.13,)"
ordering="NONE"
side="CLIENT"
"@
[System.IO.File]::WriteAllText((Join-Path $meta 'META-INF\\mods.toml'), $modsToml, (New-Object System.Text.UTF8Encoding($false)))
& $jarTool --create --file $jar --manifest $manifest -C $classes . -C $meta ."""
if old not in text:
    raise SystemExit("build-oldml.ps1 anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")

# ---------------- build-legacy.ps1 : mcmod.info for <=1.12.2 ----------------
path = Path(r"I:\mods\OptiForge\tools\build-legacy.ps1")
text = path.read_text(encoding="utf-8")

old = """& $jarTool --create --file $out --manifest $manifest -C $classes ."""
new = """# mcmod.info is what Forge <=1.12.2 reads; CurseForge's client-mod processor recognises it too.
$meta = Join-Path $root 'build\\jar-meta-legacy'
Remove-Item $meta -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $meta | Out-Null
$mcmod = @"
[{
  "modid": "optiforge",
  "name": "OptiForge",
  "description": "Loads OptiFine on Forge, including OptiFine builds that are marked Forge N/A. Put your own OptiFine jar into the optiforge/ folder.",
  "version": "$Version",
  "mcversion": "1.8.9-1.12.2",
  "authorList": ["Kynarain"],
  "credits": "OptiFine by sp614x",
  "logoFile": "optiforge/optiforge_icon.png",
  "url": "https://github.com/Kynarain/OptiForge"
}]
"@
[System.IO.File]::WriteAllText((Join-Path $meta 'mcmod.info'), $mcmod, (New-Object System.Text.UTF8Encoding($false)))
& $jarTool --create --file $out --manifest $manifest -C $classes . -C $meta ."""
if old not in text:
    raise SystemExit("build-legacy.ps1 anchor missing")
text = text.replace(old, new, 1)

old17 = """& $jarTool --create --file $out17 --manifest $manifest17 -C $classes17 ."""
new17 = """$meta17 = Join-Path $root 'build\\jar-meta-legacy17'
Remove-Item $meta17 -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $meta17 | Out-Null
$mcmod17 = @"
[{
  "modid": "optiforge",
  "name": "OptiForge",
  "description": "Loads OptiFine on Forge, including OptiFine builds that are marked Forge N/A. Put your own OptiFine jar into the optiforge/ folder.",
  "version": "$Version",
  "mcversion": "1.7.10",
  "authorList": ["Kynarain"],
  "credits": "OptiFine by sp614x",
  "logoFile": "optiforge/optiforge_icon.png",
  "url": "https://github.com/Kynarain/OptiForge"
}]
"@
[System.IO.File]::WriteAllText((Join-Path $meta17 'mcmod.info'), $mcmod17, (New-Object System.Text.UTF8Encoding($false)))
& $jarTool --create --file $out17 --manifest $manifest17 -C $classes17 . -C $meta17 ."""
if old17 in text:
    text = text.replace(old17, new17, 1)
else:
    print("warning: legacy17 jar anchor not found (leaving it alone)")

path.write_text(text, encoding="utf-8")
print("patched build scripts")
