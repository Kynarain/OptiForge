"""Make ClientLevel.getModelDataManager() lazy: the Forge field is final and its constructor initialiser (new
ModelDataManager(this)) was not a simple `new X()` so the overlay left it null (measured NPE from Forge's
TerrainParticle.updateSprite)."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old = """        int stubs = stubNeoForgeAssumedMethods(mine);"""
new = """        int stubs = stubNeoForgeAssumedMethods(mine);
        stubs += fixModelDataManager(mine);"""
if old not in text:
    raise SystemExit("stub call anchor missing")
text = text.replace(old, new, 1)

helper = '''
    /**
     * Makes ClientLevel.getModelDataManager() create the Forge manager on demand.
     *
     * <p>Forge's field is final and initialised as {@code new ModelDataManager(this)}; the overlay's simple-initialiser
     * splice does not cover that shape, so the field (and its getter) ended up null: measured NPE from Forge's
     * TerrainParticle.updateSprite the first time a block-breaking particle spawned.
     */
    private static int fixModelDataManager(ClassNode mine) {
        if (!"net/minecraft/client/multiplayer/ClientLevel".equals(mine.name)) return 0;
        String desc = "()Lnet/minecraftforge/client/model/data/ModelDataManager;";
        MethodNode getter = null;
        for (MethodNode m : mine.methods) {
            if ("getModelDataManager".equals(m.name) && desc.equals(m.desc)) getter = m;
        }
        if (getter == null) return 0;
        for (FieldNode f : mine.fields) {
            if ("modelDataManager".equals(f.name)
                    && "Lnet/minecraftforge/client/model/data/ModelDataManager;".equals(f.desc)) {
                f.access &= ~Opcodes.ACC_FINAL;
            }
        }
        getter.instructions.clear();
        getter.tryCatchBlocks.clear();
        getter.localVariables = null;
        org.objectweb.asm.tree.InsnList code = getter.instructions;
        org.objectweb.asm.LabelNode present = new org.objectweb.asm.LabelNode();
        code.add(new VarInsnNode(Opcodes.ALOAD, 0));
        code.add(new org.objectweb.asm.tree.FieldInsnNode(Opcodes.GETFIELD,
                mine.name, "modelDataManager", "Lnet/minecraftforge/client/model/data/ModelDataManager;"));
        code.add(new VarInsnNode(Opcodes.ASTORE, 1));
        code.add(new VarInsnNode(Opcodes.ALOAD, 1));
        code.add(new org.objectweb.asm.tree.JumpInsnNode(Opcodes.IFNONNULL, present));
        code.add(new VarInsnNode(Opcodes.ALOAD, 0));
        code.add(new org.objectweb.asm.tree.TypeInsnNode(Opcodes.NEW,
                "net/minecraftforge/client/model/data/ModelDataManager"));
        code.add(new org.objectweb.asm.tree.InsnNode(Opcodes.DUP));
        code.add(new VarInsnNode(Opcodes.ALOAD, 0));
        code.add(new org.objectweb.asm.tree.MethodInsnNode(Opcodes.INVOKESPECIAL,
                "net/minecraftforge/client/model/data/ModelDataManager", "<init>",
                "(Lnet/minecraft/client/multiplayer/ClientLevel;)V", false));
        code.add(new org.objectweb.asm.tree.FieldInsnNode(Opcodes.PUTFIELD,
                mine.name, "modelDataManager", "Lnet/minecraftforge/client/model/data/ModelDataManager;"));
        code.add(new VarInsnNode(Opcodes.ALOAD, 0));
        code.add(new org.objectweb.asm.tree.FieldInsnNode(Opcodes.GETFIELD,
                mine.name, "modelDataManager", "Lnet/minecraftforge/client/model/data/ModelDataManager;"));
        code.add(new VarInsnNode(Opcodes.ASTORE, 1));
        code.add(present);
        code.add(new VarInsnNode(Opcodes.ALOAD, 1));
        code.add(new org.objectweb.asm.tree.InsnNode(Opcodes.ARETURN));
        mine.maxLocals = Math.max(mine.maxLocals, 2);
        return 1;
    }

'''
anchor = "    private static int stubNeoForgeAssumedMethods(ClassNode mine) {"
if anchor not in text:
    raise SystemExit("helper anchor missing")
text = text.replace(anchor, helper + anchor, 1)
path.write_text(text, encoding="utf-8")
print("patched")
