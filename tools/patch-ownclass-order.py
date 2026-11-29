"""Move the own-class compat call after `relative` is computed (it referenced it before declaration)."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\OptifinePack.java")
text = path.read_text(encoding="utf-8")

inserted = '''                // Own classes get the compat pass too: the 26.3 ResUtils crash happens inside an OptiFine own class
                // (Path.toFile() on a jar-backed pack), and only game classes used to go through CompatFixes.
                bytes = CompatFixes.applyToOwnClass(bytes, relative.substring(0, relative.length() - 6)
                        .replace('/', '.'));
'''
if inserted not in text:
    raise SystemExit("inserted block not found")
text = text.replace(inserted, "", 1)

relative_anchor = "                String relative = obfRemap != null ? name : name.substring(prefix.length());"
if relative_anchor not in text:
    raise SystemExit("relative anchor not found")
text = text.replace(
    relative_anchor,
    relative_anchor
    + "\n"
    + inserted,
    1,
)
path.write_text(text, encoding="utf-8")
print("moved")
