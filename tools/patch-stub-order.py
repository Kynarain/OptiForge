"""The stub pass ran after an early return, so classes Forge adds nothing to (BlockState) never got their stub."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old = """        if (added.isEmpty() && methods == 0) return mineBytes;

        if (!added.isEmpty()) {"""
new = """        int stubs = stubNeoForgeAssumedMethods(mine);
        if (added.isEmpty() && methods == 0 && stubs == 0) return mineBytes;

        if (!added.isEmpty()) {"""
if old not in text:
    raise SystemExit("early-return anchor missing")
text = text.replace(old, new, 1)

old2 = """        stubNeoForgeAssumedMethods(mine);

        ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);"""
new2 = """        ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);"""
if old2 in text:
    text = text.replace(old2, new2, 1)

old3 = """    private static void stubNeoForgeAssumedMethods(ClassNode mine) {
        if ("net/minecraft/world/level/block/entity/BlockEntity".equals(mine.name)) {
            stub(mine, "invalidateCapabilities", "()V", Opcodes.RETURN);
        }"""
new3 = """    private static int stubNeoForgeAssumedMethods(ClassNode mine) {
        int count = 0;
        if ("net/minecraft/world/level/block/entity/BlockEntity".equals(mine.name)) {
            count += stub(mine, "invalidateCapabilities", "()V", Opcodes.RETURN);
        }"""
if old3 not in text:
    raise SystemExit("stub method anchor missing")
text = text.replace(old3, new3, 1)

old4 = """        if ("net/minecraft/world/level/block/state/BlockState".equals(mine.name)) {
            stub(mine, "shouldDisplayFluidOverlay",
                    "(Lnet/minecraft/world/level/BlockAndLightGetter;Lnet/minecraft/core/BlockPos;"
                            + "Lnet/minecraft/world/level/material/FluidState;)Z", Opcodes.ICONST_1);
        }
    }"""
new4 = """        if ("net/minecraft/world/level/block/state/BlockState".equals(mine.name)) {
            count += stub(mine, "shouldDisplayFluidOverlay",
                    "(Lnet/minecraft/world/level/BlockAndLightGetter;Lnet/minecraft/core/BlockPos;"
                            + "Lnet/minecraft/world/level/material/FluidState;)Z", Opcodes.ICONST_1);
        }
        return count;
    }"""
if old4 not in text:
    raise SystemExit("stub block anchor missing")
text = text.replace(old4, new4, 1)

old5 = """    private static void stub(ClassNode mine, String name, String desc, int returnOpcode) {
        for (MethodNode m : mine.methods) {
            if (name.equals(m.name) && desc.equals(m.desc)) return;
        }"""
new5 = """    private static int stub(ClassNode mine, String name, String desc, int returnOpcode) {
        for (MethodNode m : mine.methods) {
            if (name.equals(m.name) && desc.equals(m.desc)) return 0;
        }"""
if old5 not in text:
    raise SystemExit("stub signature anchor missing")
text = text.replace(old5, new5, 1)

old6 = """        mine.methods.add(stub);
        System.out.println("[OptiForge] stubbed " + mine.name + "." + name + desc);
    }"""
new6 = """        mine.methods.add(stub);
        System.out.println("[OptiForge] stubbed " + mine.name + "." + name + desc);
        return 1;
    }"""
if old6 not in text:
    raise SystemExit("stub tail anchor missing")
text = text.replace(old6, new6, 1)

path.write_text(text, encoding="utf-8")
print("patched")
