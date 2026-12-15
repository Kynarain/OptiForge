import java.nio.file.*;
import java.util.*;
import java.util.stream.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;

/**
 * For every class OptiForge patches, lists the fields and methods that exist only in Forge's binpatched class.
 *
 * Those are the members lost when 26.x patches vanilla bytes instead of Forge's: the patched class replaces Forge's,
 * so any Forge-added field (e.g. ClientLevel.partEntities) or method disappears from the runtime.
 */
public final class ForgeOverlayScan {
    public static void main(String[] args) throws Exception {
        Path patchedRoot = Paths.get(args[0]);
        Path forgeJar = Paths.get(args[1]);
        Map<String, ClassNode> forge = new HashMap<>();
        try (java.util.zip.ZipFile zip = new java.util.zip.ZipFile(forgeJar.toFile())) {
            Enumeration<? extends java.util.zip.ZipEntry> entries = zip.entries();
            while (entries.hasMoreElements()) {
                java.util.zip.ZipEntry entry = entries.nextElement();
                if (!entry.getName().endsWith(".class")) continue;
                ClassNode node = new ClassNode();
                try (java.io.InputStream in = zip.getInputStream(entry)) {
                    new ClassReader(in.readAllBytes()).accept(node, ClassReader.SKIP_CODE | ClassReader.SKIP_DEBUG
                            | ClassReader.SKIP_FRAMES);
                }
                forge.put(node.name, node);
            }
        }
        List<Path> files;
        try (Stream<Path> walk = Files.walk(patchedRoot)) {
            files = walk.filter(p -> p.toString().endsWith(".class")).collect(Collectors.toList());
        }
        int affected = 0;
        int missingFields = 0;
        int missingMethods = 0;
        for (Path file : files) {
            ClassNode mine = new ClassNode();
            new ClassReader(Files.readAllBytes(file)).accept(mine, 0);
            ClassNode theirs = forge.get(mine.name);
            if (theirs == null) continue;
            Set<String> myFields = new HashSet<>();
            for (FieldNode f : mine.fields) myFields.add(f.name);
            Set<String> myMethods = new HashSet<>();
            for (MethodNode m : mine.methods) myMethods.add(m.name + m.desc);
            List<String> lostFields = new ArrayList<>();
            for (FieldNode f : theirs.fields) if (!myFields.contains(f.name)) lostFields.add(f.name);
            List<String> lostMethods = new ArrayList<>();
            for (MethodNode m : theirs.methods) {
                if (!myMethods.contains(m.name + m.desc)) lostMethods.add(m.name + m.desc);
            }
            if (lostFields.isEmpty() && lostMethods.isEmpty()) continue;
            affected++;
            missingFields += lostFields.size();
            missingMethods += lostMethods.size();
            System.out.println(mine.name.replace('/', '.') + "  fields=" + lostFields.size()
                    + " methods=" + lostMethods.size());
            for (String f : lostFields) System.out.println("    field  " + f);
            for (String m : lostMethods) System.out.println("    method " + m);
        }
        System.out.println("---");
        System.out.println("affected classes: " + affected + ", lost fields: " + missingFields
                + ", lost methods: " + missingMethods);
    }
}
