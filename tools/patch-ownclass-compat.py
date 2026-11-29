"""Patches OptiFine's own classes (staged into -classes.jar) as well as game classes.

The ResUtils fix has to reach net/optifine/util/ResUtils, which is an OptiFine *own* class: the compat pass only
ran over patched game classes, so 26.3 kept crashing in collectFiles -> Path.toFile().
"""

from pathlib import Path

pack = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\OptifinePack.java")
text = pack.read_text(encoding="utf-8")

anchor = """                // NOTCH own classes keep their full net/optifine/... path (the cache and the staged jar are
                // keyed by the dotted name); srg-mode names lose their leading srg/."""
fix_line = """                // Own classes get the compat pass too: the 26.3 ResUtils crash happens inside an OptiFine own class
                // (Path.toFile() on a jar-backed pack), and only game classes used to go through CompatFixes.
                bytes = CompatFixes.applyToOwnClass(bytes, name.substring(0, name.length() - ".class".length())
                        .replace('/', '.'));
"""
if anchor not in text:
    raise SystemExit("own-class anchor not found")
if "applyToOwnClass" not in text:
    text = text.replace(anchor, fix_line + anchor, 1)

pack.write_text(text, encoding="utf-8")

compat = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\CompatFixes.java")
ctext = compat.read_text(encoding="utf-8")

hook = '''
    /**
     * Compat pass for OptiFine's own classes, which are staged into the generated mod jar rather than transformed as
     * game classes. Only the rules that are known to be needed there are applied.
     *
     * @param classBytes raw bytes from the OptiFine jar (already namespace-remapped)
     * @param dottedName the class's dotted binary name
     * @return the bytes to stage
     */
    public static byte[] applyToOwnClass(byte[] classBytes, String dottedName) {
        if (!"net.optifine.util.ResUtils".equals(dottedName)) return classBytes;
        ClassNode node = new ClassNode();
        new org.objectweb.asm.ClassReader(classBytes).accept(node, 0);
        int changed = neutraliseZipPathToFile(node);
        if (changed == 0) return classBytes;
        System.out.println("[OptiForge] compat fix in " + dottedName
                + ": Path.toFile() -> null for non-default filesystems x" + changed);
        org.objectweb.asm.ClassWriter writer = new org.objectweb.asm.ClassWriter(0);
        node.accept(writer);
        return writer.toByteArray();
    }
'''
last = ctext.rstrip().rfind("}")
ctext = ctext[:last] + hook + "}\n"
compat.write_text(ctext, encoding="utf-8")
print("patched")
