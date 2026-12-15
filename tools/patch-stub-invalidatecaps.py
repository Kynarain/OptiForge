"""Stub NeoForge's BlockEntity.invalidateCaps() (Forge calls it invalidateCapabilities())."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old = """        if ("net/minecraft/world/level/block/entity/BlockEntity".equals(mine.name)) {
            count += stub(mine, "invalidateCapabilities", "()V", Opcodes.RETURN);
        }"""
new = """        if ("net/minecraft/world/level/block/entity/BlockEntity".equals(mine.name)) {
            count += stub(mine, "invalidateCapabilities", "()V", Opcodes.RETURN);
            // NeoForge names the same operation invalidateCaps(); OptiFine's onChunkUnloaded patch calls it while a
            // chunk is unloaded (measured: NoSuchMethodError on block-entity chunk unload).
            count += stub(mine, "invalidateCaps", "()V", Opcodes.RETURN);
        }"""
if old not in text:
    raise SystemExit("anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched")
