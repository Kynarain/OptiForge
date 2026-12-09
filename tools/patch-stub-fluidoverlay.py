"""Stub the next NeoForge-only method pre6 calls: BlockState.shouldDisplayFluidOverlay(...) -> true."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old = """    private static void stubNeoForgeAssumedMethods(ClassNode mine) {
        if (!"net/minecraft/world/level/block/entity/BlockEntity".equals(mine.name)) return;
        for (MethodNode m : mine.methods) {
            if ("invalidateCapabilities".equals(m.name) && "()V".equals(m.desc)) return;
        }
        MethodNode stub = new MethodNode(Opcodes.ACC_PUBLIC, "invalidateCapabilities", "()V", null, null);
        stub.instructions.add(new org.objectweb.asm.tree.InsnNode(Opcodes.RETURN));
        mine.methods.add(stub);
        System.out.println("[OptiForge] stubbed BlockEntity.invalidateCapabilities()");
    }"""
new = """    private static void stubNeoForgeAssumedMethods(ClassNode mine) {
        if ("net/minecraft/world/level/block/entity/BlockEntity".equals(mine.name)) {
            stub(mine, "invalidateCapabilities", "()V", Opcodes.RETURN);
        }
        // NeoForge's IBlockStateExtension.shouldDisplayFluidOverlay defaults to true (show the overlay); Forge has no
        // such method at all, and OptiFine's FluidRenderer patch calls it while tessellating blocks (measured:
        // NoSuchMethodError on the first chunk once a world is entered).
        if ("net/minecraft/world/level/block/state/BlockState".equals(mine.name)) {
            stub(mine, "shouldDisplayFluidOverlay",
                    "(Lnet/minecraft/world/level/BlockAndLightGetter;Lnet/minecraft/core/BlockPos;"
                            + "Lnet/minecraft/world/level/material/FluidState;)Z", Opcodes.ICONST_1);
        }
    }

    private static void stub(ClassNode mine, String name, String desc, int returnOpcode) {
        for (MethodNode m : mine.methods) {
            if (name.equals(m.name) && desc.equals(m.desc)) return;
        }
        MethodNode stub = new MethodNode(Opcodes.ACC_PUBLIC, name, desc, null, null);
        if (returnOpcode == Opcodes.ICONST_1) {
            stub.instructions.add(new org.objectweb.asm.tree.InsnNode(Opcodes.ICONST_1));
            stub.instructions.add(new org.objectweb.asm.tree.InsnNode(Opcodes.IRETURN));
        } else {
            stub.instructions.add(new org.objectweb.asm.tree.InsnNode(returnOpcode));
        }
        mine.methods.add(stub);
        System.out.println("[OptiForge] stubbed " + mine.name + "." + name + desc);
    }"""
if old not in text:
    raise SystemExit("stub anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched")
