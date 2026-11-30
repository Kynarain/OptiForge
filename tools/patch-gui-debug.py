"""Adds an opt-in GUI click diagnostic for OptiFine's IGuiScreenOF.mouseClicked.

Symptom being chased: in OptiFine's Video Settings on 26.3 the buttons (Quick Info / Details / ... / Done) do nothing.
The dispatch lives entirely in OptiFine's own classes, so the first question is whether mouseClicked is even called and
what the button list looks like. With -Doptiforge.debugGui=true each click logs screen class, event and button count.
"""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\CompatFixes.java")
text = path.read_text(encoding="utf-8")

old_hook = '''    public static byte[] applyToOwnClass(byte[] classBytes, String dottedName) {
        if (!"net.optifine.util.ResUtils".equals(dottedName)) return classBytes;
        ClassNode node = new ClassNode();
        new org.objectweb.asm.ClassReader(classBytes).accept(node, 0);
        int changed = neutraliseZipPathToFile(node);
        if (changed == 0) return classBytes;'''
new_hook = '''    public static byte[] applyToOwnClass(byte[] classBytes, String dottedName) {
        ClassNode node = new ClassNode();
        new org.objectweb.asm.ClassReader(classBytes).accept(node, 0);
        int changed = 0;
        if ("net.optifine.util.ResUtils".equals(dottedName)) {
            changed += neutraliseZipPathToFile(node);
        }
        // Opt-in diagnostic for "OptiFine GUI buttons do nothing" reports: shows whether the click even reaches
        // OptiFine's interface default and how many buttons it sees.
        if (Boolean.getBoolean("optiforge.debugGui") && "net.optifine.gui.IGuiScreenOF".equals(dottedName)) {
            changed += instrumentGuiClick(node);
        }
        if (changed == 0) return classBytes;'''
if old_hook not in text:
    raise SystemExit("hook anchor missing")
text = text.replace(old_hook, new_hook, 1)

helper = '''
    /**
     * Inserts a log call at the start of {@code IGuiScreenOF.mouseClicked(MouseButtonEvent, boolean)}.
     *
     * @return number of methods instrumented (0 or 1)
     */
    private static int instrumentGuiClick(ClassNode node) {
        for (MethodNode method : node.methods) {
            if (!"mouseClicked".equals(method.name) || method.instructions.size() == 0) continue;
            if (!method.desc.startsWith("(Lnet/minecraft/client/input/MouseButtonEvent;")) continue;
            org.objectweb.asm.tree.InsnList probe = new org.objectweb.asm.tree.InsnList();
            probe.add(new org.objectweb.asm.tree.VarInsnNode(Opcodes.ALOAD, 0));
            probe.add(new org.objectweb.asm.tree.VarInsnNode(Opcodes.ALOAD, 1));
            probe.add(new org.objectweb.asm.tree.VarInsnNode(Opcodes.ALOAD, 0));
            probe.add(new org.objectweb.asm.tree.MethodInsnNode(Opcodes.INVOKEINTERFACE,
                    "net/optifine/gui/IGuiScreenOF", "getButtonList", "()Ljava/util/List;", true));
            probe.add(new org.objectweb.asm.tree.MethodInsnNode(Opcodes.INVOKEINTERFACE,
                    "java/util/List", "size", "()I", true));
            probe.add(new org.objectweb.asm.tree.MethodInsnNode(Opcodes.INVOKESTATIC,
                    "kynarain/cn/optiforge/CompatFixes", "logGuiClick",
                    "(Ljava/lang/Object;Ljava/lang/Object;I)V", false));
            method.instructions.insert(probe);
            return 1;
        }
        return 0;
    }

    /** Diagnostic sink for {@code -Doptiforge.debugGui=true}. */
    public static void logGuiClick(Object screen, Object event, int buttonCount) {
        String name = screen == null ? "null" : screen.getClass().getName();
        System.out.println("[OptiForge] gui click screen=" + name + " event=" + event + " buttons=" + buttonCount);
    }
'''

anchor = "    /** Returns the {@code File} behind {@code path}, or null when the path is not on the default filesystem. */"
if anchor not in text:
    raise SystemExit("helper anchor missing")
text = text.replace(anchor, helper + "\n" + anchor, 1)
path.write_text(text, encoding="utf-8")
print("patched")
