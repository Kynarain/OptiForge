"""Adds the OptiFine 26.3 ResUtils compatibility fix (Path.toFile on a jar-backed pack)."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\CompatFixes.java")
text = path.read_text(encoding="utf-8")

# 1. call the new fix inside apply()
anchor = '''        if (bypassNameplateEvent && dottedClassName.equals("net.minecraft.client.renderer.entity.EntityRenderer")) {
            window += bypassNameplateEvent(node);
        }'''
replacement = anchor + '''
        // OptiFine 26.3 walks every resource pack and turns a PathPackResources root into a File; a mod pack is
        // backed by a jar (ZipPath) there, so Path.toFile() throws UnsupportedOperationException during
        // ReloadableResourceManager.createReload (measured: net.optifine.util.ResUtils.collectFiles ->
        // jdk.nio.zipfs.ZipPath.toFile). The method already returns an empty array when the File is null, so the
        // zip-backed root is turned into null and the scan simply skips that pack.
        if (dottedClassName.equals("net.optifine.util.ResUtils")) {
            window += neutraliseZipPathToFile(node);
        }'''
if anchor not in text:
    raise SystemExit("apply anchor not found")
text = text.replace(anchor, replacement, 1)

# 2. helper implementation, plus the static bridge method ASM can call
helper = '''
    /**
     * Replaces {@code Path.toFile()} with a call to {@link #toFileOrNull(Path)} inside
     * {@code net.optifine.util.ResUtils}.
     *
     * <p>Why: on 26.3 OptiFine resolves resource-pack roots to a {@code File} and only supports the default
     * filesystem. A mod resource pack is a jar, so its root is a {@code ZipPath} and {@code toFile()} throws
     * {@code UnsupportedOperationException}, killing the launch during the first resource reload. The patched
     * method already treats a null File as "nothing in this pack", which is the correct answer for a zip root.
     *
     * @return number of call sites rewritten
     */
    private static int neutraliseZipPathToFile(ClassNode node) {
        int changed = 0;
        for (MethodNode method : node.methods) {
            for (AbstractInsnNode instruction : method.instructions.toArray()) {
                if (!(instruction instanceof MethodInsnNode)) continue;
                MethodInsnNode call = (MethodInsnNode) instruction;
                if (!"java/nio/file/Path".equals(call.owner) || !"toFile".equals(call.name)) continue;
                MethodInsnNode replacement = new MethodInsnNode(Opcodes.INVOKESTATIC,
                        "kynarain/cn/optiforge/CompatFixes", "toFileOrNull",
                        "(Ljava/nio/file/Path;)Ljava/io/File;", false);
                method.instructions.set(instruction, replacement);
                changed++;
            }
        }
        return changed;
    }

    /** Returns the {@code File} behind {@code path}, or null when the path is not on the default filesystem. */
    public static java.io.File toFileOrNull(java.nio.file.Path path) {
        if (path == null) return null;
        try {
            if (!java.nio.file.FileSystems.getDefault().equals(path.getFileSystem())) return null;
            return path.toFile();
        } catch (RuntimeException unsupported) {
            return null;
        }
    }
'''
last = text.rstrip().rfind("}")
text = text[:last] + helper + "}\n"
path.write_text(text, encoding="utf-8")
print("patched")
