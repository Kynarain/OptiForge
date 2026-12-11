"""NeoForge extension-interface index + interface injection for game classes.

OptiFine 26.3 K3 patches game classes as if NeoForge's extension interfaces were mixed into them
(BlockState implements IBlockStateExtension, BlockEntity implements IBlockEntityExtension, Mob implements
ILivingEntityExtension ...). Those interfaces ship inside the OptiFine jar and carry real default bodies, so the correct
shim is to add the interface to the patched class instead of guessing a no-op implementation.
"""

from pathlib import Path

root = Path(r"I:\mods\OptiForge")
src = root / "src" / "main" / "java" / "kynarain" / "cn" / "optiforge"

(src / "NeoInterfaceIndex.java").write_text('''package kynarain.cn.optiforge;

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
''', encoding="utf-8")

# ForgeOverlay: accept the index and add interfaces for missing self-calls
overlay = src / "ForgeOverlay.java"
text = overlay.read_text(encoding="utf-8")

text = text.replace(
    "    static byte[] overlay(byte[] mineBytes, byte[] forgeBytes) {",
    "    static byte[] overlay(byte[] mineBytes, byte[] forgeBytes, NeoInterfaceIndex index) {",
    1,
)

anchor = "        int stubs = stubNeoForgeAssumedMethods(mine);"
addition = """        int interfaces = addExtensionInterfaces(mine, forge, index);
        int stubs = stubNeoForgeAssumedMethods(mine);"""
text = text.replace(anchor, addition, 1)
text = text.replace(
    "        if (added.isEmpty() && methods == 0 && stubs == 0) return mineBytes;",
    "        if (added.isEmpty() && methods == 0 && stubs == 0 && interfaces == 0) return mineBytes;",
    1,
)

helper = '''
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

'''
anchor2 = "    private static int stubNeoForgeAssumedMethods(ClassNode mine) {"
if anchor2 not in text:
    raise SystemExit("overlay helper anchor missing")
text = text.replace(anchor2, helper + anchor2, 1)
overlay.write_text(text, encoding="utf-8")

# OptifinePack: build the index once and pass it
pack = src / "OptifinePack.java"
ptext = pack.read_text(encoding="utf-8")
old_call = """        List<Path> forgeJars = findForgeClientJars(gameDir, mcVersion, forgeVersion);"""
new_call = """        List<Path> forgeJars = findForgeClientJars(gameDir, mcVersion, forgeVersion);
        NeoInterfaceIndex neoInterfaces = (mcVersion != null && mcVersion.startsWith("26."))
                ? NeoInterfaceIndex.fromOptifineJar(optifineJar) : null;"""
if old_call not in ptext:
    raise SystemExit("pack anchor missing")
ptext = ptext.replace(old_call, new_call, 1)
ptext = ptext.replace(
    "byte[] mergedBytes = ForgeOverlay.overlay(entry.getValue(), forgeBytes);",
    "byte[] mergedBytes = ForgeOverlay.overlay(entry.getValue(), forgeBytes, neoInterfaces);",
    1,
)
pack.write_text(ptext, encoding="utf-8")
print("patched")
