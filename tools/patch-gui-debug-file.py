"""Switch the GUI click diagnostic from a JVM property to a marker file, and write results to a file.

Two reasons: PCL does not capture mod stdout into logs/latest.log (the 26.3 log has no [OptiForge] lines at all), and
the previous run did not carry -Doptiforge.debugGui, so the staged IGuiScreenOF had no probe. A marker file the tool
can create makes the whole thing work without asking the user to edit launcher arguments.
"""

from pathlib import Path

compat = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\CompatFixes.java")
text = compat.read_text(encoding="utf-8")

old_cond = '''        if (Boolean.getBoolean("optiforge.debugGui") && "net.optifine.gui.IGuiScreenOF".equals(dottedName)) {
            changed += instrumentGuiClick(node);
        }'''
new_cond = '''        if (guiDebugEnabled() && "net.optifine.gui.IGuiScreenOF".equals(dottedName)) {
            changed += instrumentGuiClick(node);
        }'''
if old_cond not in text:
    raise SystemExit("condition anchor missing")
text = text.replace(old_cond, new_cond, 1)

old_log = '''    /** Diagnostic sink for {@code -Doptiforge.debugGui=true}. */
    public static void logGuiClick(Object screen, Object event, int buttonCount) {
        String name = screen == null ? "null" : screen.getClass().getName();
        System.out.println("[OptiForge] gui click screen=" + name + " event=" + event + " buttons=" + buttonCount);
    }'''
new_log = '''    /**
     * True when the GUI click probe should be compiled into the staged OptiFine GUI classes: either
     * {@code -Doptiforge.debugGui=true} or the marker file {@code <game dir>/optiforge/debug-gui.txt}.
     */
    private static boolean guiDebugEnabled() {
        if (Boolean.getBoolean("optiforge.debugGui")) return true;
        java.nio.file.Path gameDir = OptifinePack.activeGameDir;
        return gameDir != null && java.nio.file.Files.exists(gameDir.resolve("optiforge").resolve("debug-gui.txt"));
    }

    /** Diagnostic sink: appends one line per click to {@code <game dir>/optiforge/gui-debug.txt}. */
    public static void logGuiClick(Object screen, Object event, int buttonCount) {
        String name = screen == null ? "null" : screen.getClass().getName();
        String line = "gui click screen=" + name + " event=" + event + " buttons=" + buttonCount;
        System.out.println("[OptiForge] " + line);
        java.nio.file.Path gameDir = OptifinePack.activeGameDir;
        if (gameDir == null) return;
        java.nio.file.Path file = gameDir.resolve("optiforge").resolve("gui-debug.txt");
        try {
            java.nio.file.Files.createDirectories(file.getParent());
            long size = java.nio.file.Files.exists(file) ? java.nio.file.Files.size(file) : 0L;
            String mode = size > 256 * 1024 ? "w" : "a";
            if ("w".equals(mode)) {
                java.nio.file.Files.write(file, new byte[0]);
            }
            java.nio.file.Files.write(file,
                    (line + System.lineSeparator()).getBytes(java.nio.charset.StandardCharsets.UTF_8),
                    java.nio.file.StandardOpenOption.CREATE, java.nio.file.StandardOpenOption.APPEND);
        } catch (Exception ignored) {
            // diagnostics only
        }
    }'''
if old_log not in text:
    raise SystemExit("log anchor missing")
text = text.replace(old_log, new_log, 1)
compat.write_text(text, encoding="utf-8")

pack = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\OptifinePack.java")
ptext = pack.read_text(encoding="utf-8")
anchor = "    public static volatile String forgeVersion = \"\";"
if "activeGameDir" not in ptext:
    ptext = ptext.replace(
        anchor,
        anchor + "\n\n    /** Game directory of the current pack build; used by diagnostics that write files. */\n"
        "    public static Path activeGameDir;",
        1,
    )
    # set it inside prepare(): right after the mcVersion assignment
    set_anchor = '        mcVersion = mcVersionForFixes == null ? "" : mcVersionForFixes;'
    if set_anchor in ptext:
        ptext = ptext.replace(set_anchor, set_anchor + "\n        activeGameDir = gameDir;", 1)
    else:
        raise SystemExit("prepare anchor missing")
    pack.write_text(ptext, encoding="utf-8")
print("patched")
