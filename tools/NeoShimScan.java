import java.nio.file.*;
import java.util.*;
import java.util.stream.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;

/**
 * Lists patched classes that call an interface default method with INVOKESPECIAL while that interface is not a direct
 * superinterface - the exact shape the JVM rejects with "Bad invokespecial instruction: interface method to invoke is
 * not in a direct superinterface". These are the classes a NeoForge shim would have to extend with the missing
 * interfaces.
 */
public final class NeoShimScan {
    public static void main(String[] args) throws Exception {
        Path patched = Paths.get(args[0]);
        List<Path> files;
        try (Stream<Path> walk = Files.walk(patched)) {
            files = walk.filter(p -> p.toString().endsWith(".class")).collect(Collectors.toList());
        }
        Map<String, Set<String>> byClass = new TreeMap<>();
        int calls = 0;
        for (Path file : files) {
            ClassNode node = new ClassNode();
            new ClassReader(Files.readAllBytes(file)).accept(node, 0);
            Set<String> direct = new HashSet<>(node.interfaces);
            Set<String> needed = new TreeSet<>();
            for (MethodNode method : node.methods) {
                for (AbstractInsnNode insn : method.instructions) {
                    if (!(insn instanceof MethodInsnNode)) continue;
                    MethodInsnNode call = (MethodInsnNode) insn;
                    if (call.getOpcode() != Opcodes.INVOKESPECIAL || !call.itf) continue;
                    calls++;
                    if (!direct.contains(call.owner)) needed.add(call.owner + "#" + call.name);
                }
            }
            if (!needed.isEmpty()) byClass.put(node.name, needed);
        }
        System.out.println("invokespecial interface calls: " + calls);
        System.out.println("classes needing an added interface: " + byClass.size());
        for (Map.Entry<String, Set<String>> entry : byClass.entrySet()) {
            System.out.println("  " + entry.getKey());
            for (String n : entry.getValue()) System.out.println("      " + n);
        }
    }
}
