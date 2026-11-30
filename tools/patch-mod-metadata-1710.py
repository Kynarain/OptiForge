"""Add mcmod.info to the 1.7.10 artifact too (the first pass missed its jar command)."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\tools\build-legacy.ps1")
text = path.read_text(encoding="utf-8")

old = """& $jarTool --create --file $out17 --manifest $manifest17 -C $stage17 ."""
new = """# mcmod.info for 1.7.10 as well: Forge 1.7.10 reads it, and CurseForge's processor recognises it as mod metadata.
$meta17 = Join-Path $root 'build\\jar-meta-legacy17'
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
& $jarTool --create --file $out17 --manifest $manifest17 -C $stage17 . -C $meta17 ."""
if old not in text:
    raise SystemExit("legacy17 anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched legacy17")
