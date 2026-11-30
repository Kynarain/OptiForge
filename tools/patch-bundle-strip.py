"""Wire the mapping-table strip into the per-version bundle for 26.x files."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\tools\make-cf-bundle.ps1")
text = path.read_text(encoding="utf-8")

old = """    & $python 'tools\\inject-target-marker.py' $source $target $line.mc $Project $Version
    if ($LASTEXITCODE -ne 0) { throw "marker injection failed for $target" }"""
new = """    & $python 'tools\\inject-target-marker.py' $source $target $line.mc $Project $Version
    if ($LASTEXITCODE -ne 0) { throw "marker injection failed for $target" }
    # 26.x runs unobfuscated and never reads the SRG->official table. Carrying 1.9 MB of f_12345_ style tokens into those
    # files made CurseForge flag them as "obfuscated code or corrupt files", so drop the table and fix index.txt there.
    if ($line.mc -like '26.*') {
        & $python 'tools\\strip-mappings.py' $target --drop '1.21-srg-to-official.tsv'
        if ($LASTEXITCODE -ne 0) { throw "mapping strip failed for $target" }
    }"""
if old not in text:
    raise SystemExit("bundle anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched bundle script")
