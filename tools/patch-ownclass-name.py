"""Fix the dotted name passed to CompatFixes.applyToOwnClass (must come from the stripped relative path)."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\OptifinePack.java")
text = path.read_text(encoding="utf-8")

old = '''                bytes = CompatFixes.applyToOwnClass(bytes, name.substring(0, name.length() - ".class".length())
                        .replace('/', '.'));'''
new = '''                bytes = CompatFixes.applyToOwnClass(bytes, relative.substring(0, relative.length() - 6)
                        .replace('/', '.'));'''
if old not in text:
    raise SystemExit("anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched")
