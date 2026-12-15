"""Skip adding NeoForge IBlockEntityExtension: Forge's IForgeBlockEntity already provides defaults (onLoad, ...) and
both kinds of default methods conflict (IncompatibleClassChangeError)."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old = """        missing.removeAll(already);"""
new = """        // Forge already injects its own extension interfaces (IForgeBlockEntity, IForgeBlockState, ...); adding the
        // NeoForge one as well makes both default methods compete (measured: IncompatibleClassChangeError, "Conflicting
        // default methods: IBlockEntityExtension.onLoad / IForgeBlockEntity.onLoad"). Forge's interface wins; the few
        // NeoForge-only methods it lacks are handled by the explicit stubs below instead.
        missing.remove("net/neoforged/neoforge/common/extensions/IBlockEntityExtension");
        missing.removeAll(already);"""
if old not in text:
    raise SystemExit("anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched")
