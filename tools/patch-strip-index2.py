"""index.txt keys the renumber table as "1.17.1-srg-renumber" (file name minus .tsv), so compare that too."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\tools\strip-mappings.py")
text = path.read_text(encoding="utf-8")

old = """                if key in dropped_ids or Path(key).name in stripped_names:"""
new = """                if key in dropped_ids or Path(key).name in stripped_names or (key + ".tsv") in stripped_names:"""
if old not in text:
    raise SystemExit("index filter anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched index filter")
