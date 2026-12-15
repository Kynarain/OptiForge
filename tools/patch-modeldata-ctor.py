"""Forge 26.3 ModelDataManager's constructor takes Level, not ClientLevel."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")
old = '"(Lnet/minecraft/client/multiplayer/ClientLevel;)V"'
new = '"(Lnet/minecraft/world/level/Level;)V"'
if old not in text:
    raise SystemExit("ctor desc not found")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("fixed ctor desc")
