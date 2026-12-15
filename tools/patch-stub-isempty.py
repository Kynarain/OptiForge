"""Stub BlockState.isEmpty()Z (NeoForge IBlockStateExtension) -> false."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old = '''        if ("net/minecraft/world/level/block/state/BlockState".equals(mine.name)) {
            count += stub(mine, "shouldDisplayFluidOverlay",'''
new = '''        if ("net/minecraft/world/level/block/state/BlockState".equals(mine.name)) {
            // NeoForge's IBlockStateExtension.isEmpty(); Forge has no such method and OptiFine's LevelChunkSection patch
            // calls it on every block update (measured: NoSuchMethodError as soon as chunks load). NeoForge's default is
            // false, i.e. "not empty", which keeps the vanilla code path.
            count += stub(mine, "isEmpty", "()Z", Opcodes.ICONST_0);
            count += stub(mine, "shouldDisplayFluidOverlay",'''
if old not in text:
    raise SystemExit("anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched")
