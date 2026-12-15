import java.nio.file.*;
import java.util.*;
import java.util.stream.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;

/**
 * Counts the calls OptiFine's patched classes make to methods that Forge's own classes do not declare.
 *
 * Those are the NeoForge-only APIs pre3 assumes (BlockState.shouldDisplayFluidOverlay, BlockEntity.invalidateCapabilities,
 * ...). Each one needs a shim; the count sizes the remaining work.
 */
public final class NeoCallScan {
    public static void main(String[] args) throws Exception {
        Path patchedRoot = Paths.get(args[0]);
        Path forgeJar = Paths.get(args[1]);
        Map<String, Set<String>> forge = new HashMap<>();
        try (java.util.zip.ZipFile zip = new java.util.zip.ZipFile(forgeJar.toFile())) {
            Enumeration<? extends java.util.zip.ZipEntry> entries = zip.entries();
            while (entries.hasMoreElements()) {
                java.util.zip.ZipEntry entry = entries.nextElement();
                if (!entry.getName().endsWith(".class")) continue;
                ClassNode node = new ClassNode();
                try (java.io.InputStream in = zip.getInputStream(entry)) {
                    new ClassReader(in.readAllBytes()).accept(node, ClassReader.SKIP_CODE);
                }
                Set<String> keys = new HashSet<>();
                for (MethodNode m : node.methods) keys.add(m.name + m.desc);
                forge.put(node.name, keys);
            }
        }
        List<Path> files;
        try (Stream<Path> walk = Files.walk(patchedRoot)) {
            files = walk.filter(p -> p.toString().endsWith(".class")).collect(Collectors.toList());
        }
        Map<String, Integer> missing = new TreeMap<>();
        for (Path file : files) {
            ClassNode node = new ClassNode();
            new ClassReader(Files.readAllBytes(file)).accept(node, 0);
            for (MethodNode m : node.methods) {
                for (AbstractInsnNode insn : m.instructions) {
                    if (!(insn instanceof MethodInsnNode)) continue;
                    MethodInsnNode call = (MethodInsnNode) insn;
                    Set<String> keys = forge.get(call.owner);
                    if (keys == null) continue;
                    if (keys.contains(call.name + call.desc)) continue;
                    missing.merge(call.owner.replace('/', '.') + "." + call.name + call.desc, 1, Integer::sum);
                }
            }
        }
        System.out.println("missing-on-forge call sites: " + missing.size());
        missing.forEach((k, v) -> System.out.println("  " + k + "  x" + v));
    }
}
