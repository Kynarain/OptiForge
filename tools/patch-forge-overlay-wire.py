"""Adds the Forge member overlay to the pack build (26.x): patched classes get Forge's added fields and methods back."""

from pathlib import Path

# ---- 1) the overlay class itself ----
target = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
target.write_text('''package kynarain.cn.optiforge;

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
    static byte[] overlay(byte[] mineBytes, byte[] forgeBytes) {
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
        if (added.isEmpty() && methods == 0) return mineBytes;

        if (!added.isEmpty()) {
            for (MethodNode forgeInit : forge.methods) {
                if (!"<init>".equals(forgeInit.name)) continue;
                for (MethodNode myInit : mine.methods) {
                    if (!"<init>".equals(myInit.name) || !myInit.desc.equals(forgeInit.desc)) continue;
                    spliceFieldInits(forgeInit, myInit, added, forge.name);
                }
            }
        }
        ClassWriter writer = new ClassWriter(0);
        mine.accept(writer);
        return writer.toByteArray();
    }

    private static void spliceFieldInits(MethodNode source, MethodNode target, Set<String> fieldNames, String owner) {
        List<AbstractInsnNode> block = new ArrayList<>();
        for (AbstractInsnNode insn : source.instructions) {
            if (!(insn instanceof FieldInsnNode)) continue;
            FieldInsnNode put = (FieldInsnNode) insn;
            if (put.getOpcode() != Opcodes.PUTFIELD || !owner.equals(put.owner) || !fieldNames.contains(put.name)) {
                continue;
            }
            List<AbstractInsnNode> current = new ArrayList<>();
            AbstractInsnNode cursor = put;
            while (cursor != null) {
                current.add(0, cursor);
                if (cursor instanceof VarInsnNode && cursor.getOpcode() == Opcodes.ALOAD
                        && ((VarInsnNode) cursor).var == 0) {
                    break;
                }
                cursor = cursor.getPrevious();
            }
            block.addAll(current);
        }
        if (block.isEmpty()) return;
        AbstractInsnNode returnInsn = target.instructions.getLast();
        while (returnInsn != null && returnInsn.getOpcode() != Opcodes.RETURN) returnInsn = returnInsn.getPrevious();
        if (returnInsn == null) return;
        for (AbstractInsnNode insn : block) target.instructions.insertBefore(returnInsn, insn);
    }
}
''', encoding="utf-8")

# ---- 2) wire it into OptifinePack ----
pack = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\OptifinePack.java")
text = pack.read_text(encoding="utf-8")

anchor = """        Map<String, Path> own = new LinkedHashMap<>();
        if (cacheRoot != null) {"""
insert = """        // Forge adds members to classes OptiFine also patches (ClientLevel.partEntities, BlockEntity.invalidateCapabilities,
        // ...). Patching vanilla bytes replaces Forge's class, so those members vanish and the game dies later with NPE
        // or NoSuchMethodError. Re-attach them from Forge's own client jar.
        if (mcVersion != null && mcVersion.startsWith("26.") && !forgeClients.isEmpty()) {
            int merged = 0;
            Map<String, byte[]> updates = new LinkedHashMap<>();
            try (ZipFile forgeZip = new ZipFile(forgeClients.get(0).toFile())) {
                for (Map.Entry<String, byte[]> entry : patched.entrySet()) {
                    ZipEntry ze = forgeZip.getEntry(entry.getKey().replace('.', '/') + ".class");
                    if (ze == null) continue;
                    byte[] forgeBytes;
                    try (InputStream in = forgeZip.getInputStream(ze)) {
                        forgeBytes = J8.readAll(in);
                    }
                    byte[] mergedBytes = ForgeOverlay.overlay(entry.getValue(), forgeBytes);
                    if (mergedBytes != entry.getValue()) {
                        updates.put(entry.getKey(), mergedBytes);
                        merged++;
                    }
                }
            } catch (IOException e) {
                notes.append("forge member overlay failed: ").append(e).append('\\n');
            }
            patched.putAll(updates);
            notes.append("forge member overlay: ").append(merged).append(" class(es) restored\\n");
        }
        Map<String, Path> own = new LinkedHashMap<>();
        if (cacheRoot != null) {"""
if anchor not in text:
    raise SystemExit("overlay insertion anchor missing")
text = text.replace(anchor, insert, 1)
pack.write_text(text, encoding="utf-8")
print("patched")
