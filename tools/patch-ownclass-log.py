"""Make the own-class log line generic (it used to claim a Path.toFile rewrite even for the GUI diagnostic)."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\CompatFixes.java")
text = path.read_text(encoding="utf-8")

old = '''        System.out.println("[OptiForge] compat fix in " + dottedName
                + ": Path.toFile() -> null for non-default filesystems x" + changed);'''
new = '''        System.out.println("[OptiForge] own-class pass in " + dottedName + ": " + changed + " edit(s)");'''
if old not in text:
    raise SystemExit("log anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("fixed")
