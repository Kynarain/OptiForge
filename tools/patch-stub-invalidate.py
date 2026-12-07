"""Stub the NeoForge-only method OptiFine pre3's BlockEntity patch calls but Forge does not define."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old = """        ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);"""
new = """        stubNeoForgeAssumedMethods(mine);

        ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);"""
if old not in text:
    raise SystemExit("writer anchor missing")
text = text.replace(old, new, 1)

helper = '''
    /**
     * NeoForge methods OptiFine 26.3 pre3+ patches call on classes that exist on Forge too, but with a different API.
     *
     * <p>{@code BlockEntity.clearRemoved()} calls {@code invalidateCapabilities()} - a NeoForge method that Forge simply
     * does not have (measured: NoSuchMethodError once a chunk with block entities loads). The call only clears Forge
     * capability caches, so a no-op is the correct shim.
     */
    private static void stubNeoForgeAssumedMethods(ClassNode mine) {
        if (!"net/minecraft/world/level/block/entity/BlockEntity".equals(mine.name)) return;
        for (MethodNode m : mine.methods) {
            if ("invalidateCapabilities".equals(m.name) && "()V".equals(m.desc)) return;
        }
        MethodNode stub = new MethodNode(Opcodes.ACC_PUBLIC, "invalidateCapabilities", "()V", null, null);
        stub.instructions.add(new org.objectweb.asm.tree.InsnNode(Opcodes.RETURN));
        mine.methods.add(stub);
        System.out.println("[OptiForge] stubbed BlockEntity.invalidateCapabilities()");
    }

'''
anchor = "    private static void spliceFieldInits("
if anchor not in text:
    raise SystemExit("helper anchor missing")
text = text.replace(anchor, helper + anchor, 1)
path.write_text(text, encoding="utf-8")
print("patched")
