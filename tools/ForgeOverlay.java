import java.nio.file.*;
import java.util.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;

/**
 * Overlays members that Forge adds to a class onto OptiForge's patched (vanilla-based) version of the same class.
 *
 * Why: on 26.x the pack patches the vanilla jar, so the patched class replaces Forge's binpatched class. Every field
 * and method Forge injected disappears - ClientLevel lost {@code partEntities} and {@code modelDataManager} together
 * with their constructor initialisation, which is exactly the NPE seen when joining a world with OptiFine 26.3 pre3.
 *
 * Fields are copied together with their initialisation statements from Forge's constructor; methods are copied verbatim.
 */
public final class ForgeOverlay {
    public static void main(String[] args) throws Exception {
        Path minePath = Paths.get(args[0]);
        Path forgePath = Paths.get(args[1]);
        Path outPath = Paths.get(args[2]);
        ClassNode mine = new ClassNode();
        new ClassReader(Files.readAllBytes(minePath)).accept(mine, 0);
        ClassNode forge = new ClassNode();
        new ClassReader(Files.readAllBytes(forgePath)).accept(forge, 0);
        int fields = 0;
        int methods = 0;

        Set<String> myFields = new HashSet<>();
        for (FieldNode f : mine.fields) myFields.add(f.name);
        Set<String> added = new LinkedHashSet<>();
        for (FieldNode f : forge.fields) {
            if (myFields.contains(f.name)) continue;
            mine.fields.add(f);
            added.add(f.name);
            fields++;
        }

        Set<String> myMethods = new HashSet<>();
        for (MethodNode m : mine.methods) myMethods.add(m.name + m.desc);
        for (MethodNode m : forge.methods) {
            if (myMethods.contains(m.name + m.desc)) continue;
            if ("<init>".equals(m.name) || "<clinit>".equals(m.name)) continue;
            mine.methods.add(m);
            methods++;
        }

        // Copy the constructor statements that initialise the newly added fields.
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
        Files.write(outPath, writer.toByteArray());
        System.out.println("overlay " + mine.name + ": +" + fields + " field(s), +" + methods + " method(s)"
                + (added.isEmpty() ? "" : " fields=" + added));
    }

    /** Copies {@code new X(); putfield <field>} blocks for the given fields from Forge's constructor into ours. */
    private static void spliceFieldInits(MethodNode source, MethodNode target, Set<String> fieldNames, String owner) {
        List<AbstractInsnNode> block = new ArrayList<>();
        for (AbstractInsnNode insn : source.instructions) {
            if (insn instanceof FieldInsnNode) {
                FieldInsnNode put = (FieldInsnNode) insn;
                if (put.getOpcode() == Opcodes.PUTFIELD && owner.equals(put.owner) && fieldNames.contains(put.name)) {
                    // Walk back to the ALOAD 0 that starts this initialiser.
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
            }
        }
        if (block.isEmpty()) return;
        AbstractInsnNode returnInsn = target.instructions.getLast();
        while (returnInsn != null && returnInsn.getOpcode() != Opcodes.RETURN) {
            returnInsn = returnInsn.getPrevious();
        }
        if (returnInsn == null) return;
        for (AbstractInsnNode insn : block) {
            target.instructions.insertBefore(returnInsn, insn);
        }
    }
}
