package kynarain.cn.optiforge;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.AbstractInsnNode;
import org.objectweb.asm.tree.ClassNode;
import org.objectweb.asm.tree.FieldInsnNode;
import org.objectweb.asm.tree.FieldNode;
import org.objectweb.asm.tree.MethodNode;
import org.objectweb.asm.tree.VarInsnNode;

/**
 * Re-attaches the members Forge adds to a class onto OptiForge's patched (vanilla-based) version of it.
 *
 * <p>On the 26.x line the pack patches the vanilla jar, so a patched class replaces Forge's binpatched class and
 * everything Forge injected into it disappears: {@code ClientLevel.partEntities} together with its constructor
 * initialisation (measured: NPE in {@code ClientLevel.getPartEntities} when joining a world with OptiFine 26.3 pre3),
 * {@code BlockEntity.invalidateCapabilities} (measured: NoSuchMethodError from {@code clearRemoved}) and so on.
 *
 * <p>Fields come back with the constructor statements that initialise them, methods verbatim.
 */
final class ForgeOverlay {
    private ForgeOverlay() {
    }

    /** @return the merged class, or the input when Forge added nothing */
    static byte[] overlay(byte[] mineBytes, byte[] forgeBytes, NeoInterfaceIndex index) {
        ClassNode mine = new ClassNode();
        new ClassReader(mineBytes).accept(mine, 0);
        ClassNode forge = new ClassNode();
        new ClassReader(forgeBytes).accept(forge, 0);

        Set<String> myFields = new HashSet<>();
        for (FieldNode f : mine.fields) myFields.add(f.name);
        Set<String> added = new LinkedHashSet<>();
        for (FieldNode f : forge.fields) {
            if (myFields.contains(f.name)) continue;
            mine.fields.add(f);
            added.add(f.name);
        }

        Set<String> myMethods = new HashSet<>();
        for (MethodNode m : mine.methods) myMethods.add(m.name + m.desc);
        int methods = 0;
        for (MethodNode m : forge.methods) {
            if (myMethods.contains(m.name + m.desc)) continue;
            if ("<init>".equals(m.name) || "<clinit>".equals(m.name)) continue;
            mine.methods.add(m);
            methods++;
        }
        int interfaces = addExtensionInterfaces(mine, forge, index);
        int stubs = stubNeoForgeAssumedMethods(mine);
        if (added.isEmpty() && methods == 0 && stubs == 0 && interfaces == 0) return mineBytes;

        if (!added.isEmpty()) {
            for (MethodNode forgeInit : forge.methods) {
                if (!"<init>".equals(forgeInit.name)) continue;
                for (MethodNode myInit : mine.methods) {
                    if (!"<init>".equals(myInit.name) || !myInit.desc.equals(forgeInit.desc)) continue;
                    spliceFieldInits(forgeInit, myInit, added, forge.name);
                }
            }
        }
        ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);
        mine.accept(writer);
        return writer.toByteArray();
    }


    /**
     * NeoForge methods OptiFine 26.3 pre3+ patches call on classes that exist on Forge too, but with a different API.
     *
     * <p>{@code BlockEntity.clearRemoved()} calls {@code invalidateCapabilities()} - a NeoForge method that Forge simply
     * does not have (measured: NoSuchMethodError once a chunk with block entities loads). The call only clears Forge
     * capability caches, so a no-op is the correct shim.
     */

    /**
     * Adds NeoForge extension interfaces a patched class is expected to implement.
     *
     * <p>OptiFine's patch calls methods like {@code BlockState.isEmpty()} or
     * {@code BlockEntity.invalidateCapabilities()} that only exist because NeoForge mixes
     * {@code IBlockStateExtension} / {@code IBlockEntityExtension} into those classes. The interfaces ship inside the
     * OptiFine jar with real default bodies, so declaring them is both simpler and more correct than a stub.
     *
     * @return number of interfaces added
     */
    private static int addExtensionInterfaces(ClassNode mine, ClassNode forge, NeoInterfaceIndex index) {
        if (index == null) return 0;
        java.util.Set<String> already = new java.util.HashSet<>(mine.interfaces);
        java.util.Set<String> forgeMethods = new java.util.HashSet<>();
        for (MethodNode m : forge.methods) forgeMethods.add(m.name + m.desc);
        java.util.Set<String> missing = new java.util.LinkedHashSet<>();
        for (MethodNode m : mine.methods) {
            for (AbstractInsnNode insn : m.instructions) {
                if (!(insn instanceof org.objectweb.asm.tree.MethodInsnNode)) continue;
                org.objectweb.asm.tree.MethodInsnNode call = (org.objectweb.asm.tree.MethodInsnNode) insn;
                if (!mine.name.equals(call.owner)) continue;
                if (forgeMethods.contains(call.name + call.desc)) continue;
                String itf = index.interfaceFor(call.name, call.desc);
                if (itf != null) missing.add(itf);
            }
        }
        missing.removeAll(already);
        for (String itf : missing) {
            mine.interfaces.add(itf);
            System.out.println("[OptiForge] neoforge extension interface on " + mine.name + ": " + itf);
        }
        return missing.size();
    }

    private static int stubNeoForgeAssumedMethods(ClassNode mine) {
        int count = 0;
        if ("net/minecraft/world/level/block/entity/BlockEntity".equals(mine.name)) {
            count += stub(mine, "invalidateCapabilities", "()V", Opcodes.RETURN);
        }
        // NeoForge's IBlockStateExtension.shouldDisplayFluidOverlay defaults to true (show the overlay); Forge has no
        // such method at all, and OptiFine's FluidRenderer patch calls it while tessellating blocks (measured:
        // NoSuchMethodError on the first chunk once a world is entered).
        if ("net/minecraft/world/level/block/state/BlockState".equals(mine.name)) {
            // NeoForge's IBlockStateExtension.isEmpty(); Forge has no such method and OptiFine's LevelChunkSection patch
            // calls it on every block update (measured: NoSuchMethodError as soon as chunks load). NeoForge's default is
            // false, i.e. "not empty", which keeps the vanilla code path.
            count += stub(mine, "isEmpty", "()Z", Opcodes.ICONST_0);
            count += stub(mine, "shouldDisplayFluidOverlay",
                    "(Lnet/minecraft/world/level/BlockAndLightGetter;Lnet/minecraft/core/BlockPos;"
                            + "Lnet/minecraft/world/level/material/FluidState;)Z", Opcodes.ICONST_1);
        }
        return count;
    }

    private static int stub(ClassNode mine, String name, String desc, int returnOpcode) {
        for (MethodNode m : mine.methods) {
            if (name.equals(m.name) && desc.equals(m.desc)) return 0;
        }
        MethodNode stub = new MethodNode(Opcodes.ACC_PUBLIC, name, desc, null, null);
        if (returnOpcode == Opcodes.ICONST_1 || returnOpcode == Opcodes.ICONST_0) {
            stub.instructions.add(new org.objectweb.asm.tree.InsnNode(returnOpcode));
            stub.instructions.add(new org.objectweb.asm.tree.InsnNode(Opcodes.IRETURN));
        } else {
            stub.instructions.add(new org.objectweb.asm.tree.InsnNode(returnOpcode));
        }
        mine.methods.add(stub);
        System.out.println("[OptiForge] stubbed " + mine.name + "." + name + desc);
        return 1;
    }

    private static void spliceFieldInits(MethodNode source, MethodNode target, Set<String> fieldNames, String owner) {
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
}
