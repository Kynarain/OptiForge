package kynarain.cn.optiforge;

import java.io.InputStream;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

import org.objectweb.asm.ClassReader;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.ClassNode;
import org.objectweb.asm.tree.MethodNode;

/** Maps {@code name + desc} of a NeoForge extension-interface method to the interface that declares it. */
final class NeoInterfaceIndex {
    private final Map<String, String> byMethod = new HashMap<>();

    static NeoInterfaceIndex fromOptifineJar(java.nio.file.Path optifineJar) {
        NeoInterfaceIndex index = new NeoInterfaceIndex();
        try (ZipFile zip = new ZipFile(optifineJar.toFile())) {
            Enumeration<? extends ZipEntry> entries = zip.entries();
            while (entries.hasMoreElements()) {
                ZipEntry entry = entries.nextElement();
                String name = entry.getName();
                if (!name.contains("/net/neoforged/") || !name.endsWith(".class")) continue;
                ClassNode node = new ClassNode();
                try (InputStream in = zip.getInputStream(entry)) {
                    new ClassReader(in.readAllBytes()).accept(node, ClassReader.SKIP_CODE);
                }
                if ((node.access & Opcodes.ACC_INTERFACE) == 0) continue;
                for (MethodNode method : node.methods) {
                    if ((method.access & Opcodes.ACC_ABSTRACT) != 0) continue;
                    if ("<init>".equals(method.name) || "<clinit>".equals(method.name)) continue;
                    index.byMethod.putIfAbsent(method.name + method.desc, node.name);
                }
            }
        } catch (Exception ignored) {
            // no index: the overlay falls back to the explicit stubs
        }
        return index;
    }

    /** @return internal name of the extension interface declaring this default method, or null */
    String interfaceFor(String methodName, String desc) {
        return byMethod.get(methodName + desc);
    }
}
