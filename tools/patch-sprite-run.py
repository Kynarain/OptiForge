"""Add the 3-argument SpriteSource.run default (NeoForge's resource-filter parameter) delegating to the 2-arg method."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old = """        if ("net/minecraft/world/level/block/state/BlockState".equals(mine.name)) {"""
new = """        if ("net/minecraft/client/renderer/texture/atlas/SpriteSource".equals(mine.name)) {
            missingRun = addSpriteSourceRun(mine);
        }
        if ("net/minecraft/world/level/block/state/BlockState".equals(mine.name)) {"""
if old not in text:
    raise SystemExit("stub anchor missing")
text = text.replace(old, new, 1)

helper = '''
    private static int missingRun = 0;

    /**
     * NeoForge's SpriteSource has {@code run(ResourceManager, Output, Set)}; OptiFine 26.3 K3 is compiled against it
     * (measured: NoSuchMethodError from SpriteSourceList.lambda$list$0 while building the sprite atlas). Forge only ever
     * calls the two-argument form, so the three-argument default simply forwards to it and ignores the name filter.
     */
    private static int addSpriteSourceRun(ClassNode mine) {
        for (MethodNode m : mine.methods) {
            if ("run".equals(m.name) && m.desc.startsWith("(Lnet/minecraft/server/packs/resources/ResourceManager;"
                    + "Lnet/minecraft/client/renderer/texture/atlas/SpriteSource$Output;Ljava/util/Set;")) {
                return 0;
            }
        }
        String desc = "(Lnet/minecraft/server/packs/resources/ResourceManager;"
                + "Lnet/minecraft/client/renderer/texture/atlas/SpriteSource$Output;Ljava/util/Set;)V";
        MethodNode stub = new MethodNode(Opcodes.ACC_PUBLIC, "run", desc, null, null);
        stub.instructions.add(new VarInsnNode(Opcodes.ALOAD, 0));
        stub.instructions.add(new VarInsnNode(Opcodes.ALOAD, 1));
        stub.instructions.add(new VarInsnNode(Opcodes.ALOAD, 2));
        stub.instructions.add(new org.objectweb.asm.tree.MethodInsnNode(Opcodes.INVOKEINTERFACE,
                "net/minecraft/client/renderer/texture/atlas/SpriteSource", "run",
                "(Lnet/minecraft/server/packs/resources/ResourceManager;"
                        + "Lnet/minecraft/client/renderer/texture/atlas/SpriteSource$Output;)V", true));
        stub.instructions.add(new org.objectweb.asm.tree.InsnNode(Opcodes.RETURN));
        mine.methods.add(stub);
        System.out.println("[OptiForge] shimmed SpriteSource.run(ResourceManager, Output, Set) -> 2-arg run");
        return 1;
    }

'''
anchor = "    private static int stubNeoForgeAssumedMethods(ClassNode mine) {"
if anchor not in text:
    raise SystemExit("helper anchor missing")
text = text.replace(anchor, helper + anchor, 1)
path.write_text(text, encoding="utf-8")
print("patched")
