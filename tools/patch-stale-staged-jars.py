"""Delete stale generated OptiForge-*-classes.jar files when a new one is staged.

Root cause of "OptiFine's video settings buttons do nothing" on the user's 26.3 client: after upgrading OptiForge the
mods folder still held the *previous* version's staged jar (OptiForge-1.0.6-classes.jar next to 1.1.0's). OptiFine's own
GUI classes were then served from the stale jar while the patched game classes came from the current pack, so the two
halves of OptiFine disagreed and clicks landed nowhere. Cleaning mods/ of the old staged jar and letting the pack rebuild
fixed it.

This makes the tool do that cleanup itself instead of relying on the user.
"""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\OptifinePack.java")
text = path.read_text(encoding="utf-8")

anchor = """        Path mods = gameDir.resolve("mods");
        Files.createDirectories(mods);
        Path target = mods.resolve(stagedJarName());"""

replacement = """        Path mods = gameDir.resolve("mods");
        Files.createDirectories(mods);
        Path target = mods.resolve(stagedJarName());
        // Remove staged jars from earlier OptiForge versions. Leaving them behind is not harmless: the game then loads
        // OptiFine's own GUI/renderer classes from the stale jar while the patched game classes come from the current
        // pack, and the mismatch shows up as "nothing reacts" in OptiFine's screens. Measured on 26.3: a leftover
        // OptiForge-1.0.6-classes.jar next to 1.1.0 made every Video Settings button dead until mods/ was cleaned.
        removeStaleStagedJars(mods, target, notes);"""

if anchor not in text:
    raise SystemExit("writeLibraryMod anchor missing")
text = text.replace(anchor, replacement, 1)

helper = '''
    /** Deletes {@code OptiForge-*-classes.jar} files in {@code mods} other than {@code keep}. */
    private static void removeStaleStagedJars(Path mods, Path keep, StringBuilder notes) {
        try (java.nio.file.DirectoryStream<Path> stream =
                     java.nio.file.Files.newDirectoryStream(mods, "OptiForge-*-classes.jar")) {
            for (Path candidate : stream) {
                if (sameFile(candidate, keep)) continue;
                try {
                    java.nio.file.Files.delete(candidate);
                    notes.append("removed stale staged jar: ").append(candidate.getFileName()).append('\\n');
                } catch (IOException ignored) {
                    notes.append("could not remove stale staged jar: ").append(candidate.getFileName()).append('\\n');
                }
            }
        } catch (IOException ignored) {
            // mods/ unreadable: nothing to clean
        }
    }

'''

marker = "    private static void writeLibraryMod(Path gameDir, String key, Map<String, Path> own,"
if "removeStaleStagedJars" not in text.split("writeLibraryMod")[0]:
    text = text.replace(marker, helper + marker, 1)

path.write_text(text, encoding="utf-8")
print("patched")
