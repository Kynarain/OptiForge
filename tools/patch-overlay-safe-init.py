"""Make the overlay's constructor splicing safe: only simple `new X()` initialisers, default value otherwise, and
recompute max stack (the previous run corrupted VertexFormat.<init> with a partial expression)."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old_splice = text[text.index("    private static void spliceFieldInits"):text.rindex("}")]
new_splice = '''    private static void spliceFieldInits(MethodNode source, MethodNode target, Set<String> fieldNames, String owner) {
        java.util.Map<String, org.objectweb.asm.tree.InsnList> simple = new java.util.LinkedHashMap<>();
        java.util.Map<String, org.objectweb.asm.Type> types = new java.util.LinkedHashMap<>();
        for (AbstractInsnNode insn : source.instructions) {
            if (!(insn instanceof FieldInsnNode)) continue;
            FieldInsnNode put = (FieldInsnNode) insn;
            if (put.getOpcode() != Opcodes.PUTFIELD || !owner.equals(put.owner) || !fieldNames.contains(put.name)) {
                continue;
            }
            // Walk back from putfield: [ALOAD 0][NEW][DUP][INVOKESPECIAL <init>] is the only shape we can splice
            // verbatim. Anything more complex (builders, method calls) is replaced by a null/0 default, because a
            // partial expression corrupts the operand stack (measured: VerifyError in VertexFormat.<init>).
            AbstractInsnNode init = put.getPrevious();
            AbstractInsnNode dup = init == null ? null : init.getPrevious();
            AbstractInsnNode newInsn = dup == null ? null : dup.getPrevious();
            AbstractInsnNode load = newInsn == null ? null : newInsn.getPrevious();
            boolean simpleShape = init != null && init.getOpcode() == Opcodes.INVOKESPECIAL
                    && dup != null && dup.getOpcode() == Opcodes.DUP
                    && newInsn != null && newInsn.getOpcode() == Opcodes.NEW
                    && load != null && load.getOpcode() == Opcodes.ALOAD;
            org.objectweb.asm.tree.InsnList list = new org.objectweb.asm.tree.InsnList();
            list.add(new VarInsnNode(Opcodes.ALOAD, 0));
            if (simpleShape) {
                list.add(newInsn.clone(null));
                list.add(new org.objectweb.asm.tree.InsnNode(Opcodes.DUP));
                list.add(init.clone(null));
            } else {
                String fieldDesc = put.desc;
                if (fieldDesc.startsWith("[") || fieldDesc.startsWith("L")) {
                    list.add(new org.objectweb.asm.tree.InsnNode(Opcodes.ACONST_NULL));
                } else if ("J".equals(fieldDesc)) {
                    list.add(new org.objectweb.asm.tree.InsnNode(Opcodes.LCONST_0));
                } else if ("D".equals(fieldDesc)) {
                    list.add(new org.objectweb.asm.tree.InsnNode(Opcodes.DCONST_0));
                } else if ("F".equals(fieldDesc)) {
                    list.add(new org.objectweb.asm.tree.InsnNode(Opcodes.FCONST_0));
                } else {
                    list.add(new org.objectweb.asm.tree.InsnNode(Opcodes.ICONST_0));
                }
            }
            list.add(put.clone(null));
            simple.put(put.name, list);
        }
        if (simple.isEmpty()) return;
        AbstractInsnNode returnInsn = target.instructions.getLast();
        while (returnInsn != null && returnInsn.getOpcode() != Opcodes.RETURN) returnInsn = returnInsn.getPrevious();
        if (returnInsn == null) return;
        for (org.objectweb.asm.tree.InsnList list : simple.values()) {
            target.instructions.insertBefore(returnInsn, list);
        }
    }
'''
text = text.replace(old_splice, new_splice, 1)
text = text.replace("ClassWriter writer = new ClassWriter(0);", "ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);")
path.write_text(text, encoding="utf-8")
print("patched")
