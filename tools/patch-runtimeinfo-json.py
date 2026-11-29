"""Resolve MC/Forge versions from the version json when the profile id is custom (26.3-Forge-pretest).

The launcher passes --version <profile id>, and OptiForge only understood ids shaped like "1.21-forge-51.0.33" or
"neoforge-21.4.149". A user-visible, hand-named profile ("26.3-Forge-pretest") therefore degraded to
"Minecraft <unknown>" and no base jar was found. The version json that the launcher itself uses carries inheritsFrom
and the Forge library coordinates, so those are read as the next fallback.
"""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\RuntimeInfo.java")
text = path.read_text(encoding="utf-8")

anchor = '''        // Explicit overrides win, for rigs whose profile id does not follow any convention.
        mc = orDefault(System.getProperty("optiforge.mc"), mc);
        forge = orDefault(System.getProperty("optiforge.forge"), forge);'''

replacement = '''        // A profile can be named anything the user likes ("26.3-Forge-pretest"), and the launcher only passes that
        // id. The version json next to it states inheritsFrom (the Minecraft version) and the Forge library
        // coordinates, so read those before giving up.
        if (mc.isEmpty() || forge.isEmpty()) {
            String[] fromJson = versionsFromJson(fallbackGameDir, versionArg);
            if (mc.isEmpty() && fromJson[0] != null) mc = fromJson[0];
            if (forge.isEmpty() && fromJson[1] != null) forge = fromJson[1];
        }

        // Explicit overrides win, for rigs whose profile id does not follow any convention.
        mc = orDefault(System.getProperty("optiforge.mc"), mc);
        forge = orDefault(System.getProperty("optiforge.forge"), forge);'''

if anchor not in text:
    raise SystemExit("anchor not found")
text = text.replace(anchor, replacement, 1)

helper = '''
    /**
     * Reads the Minecraft and Forge versions out of {@code <version id>.json}.
     *
     * <p>The json is looked up where launchers put it: under the game directory's {@code versions/} folder, directly
     * in the game directory (a version folder used as game dir, which is how the packaged test clients are laid out),
     * and one or two levels above. {@code inheritsFrom} is the Minecraft version; the Forge version comes from a
     * library coordinate such as {@code net.minecraftforge:forge:26.3-66.1.9:universal}.
     *
     * @return {minecraftVersion, forgeVersion}; either element is null when it could not be determined
     */
    private static String[] versionsFromJson(Path fallbackGameDir, String versionId) {
        String[] result = new String[2];
        if (versionId == null || versionId.trim().isEmpty()) return result;
        java.util.List<Path> candidates = new java.util.ArrayList<>();
        if (fallbackGameDir != null) {
            candidates.add(fallbackGameDir.resolve("versions").resolve(versionId).resolve(versionId + ".json"));
            candidates.add(fallbackGameDir.resolve(versionId + ".json"));
            Path parent = fallbackGameDir.getParent();
            if (parent != null) {
                candidates.add(parent.resolve("versions").resolve(versionId).resolve(versionId + ".json"));
                Path grand = parent.getParent();
                if (grand != null) {
                    candidates.add(grand.resolve("versions").resolve(versionId).resolve(versionId + ".json"));
                }
            }
        }
        Path home = null;
        String userHome = System.getProperty("user.home", "");
        if (!userHome.isEmpty()) {
            home = java.nio.file.Paths.get(userHome).resolve(".minecraft");
            candidates.add(home.resolve("versions").resolve(versionId).resolve(versionId + ".json"));
        }
        for (Path candidate : candidates) {
            if (candidate == null || !java.nio.file.Files.isRegularFile(candidate)) continue;
            try {
                String text = new String(java.nio.file.Files.readAllBytes(candidate),
                        java.nio.charset.StandardCharsets.UTF_8);
                java.util.regex.Matcher inherits = java.util.regex.Pattern
                        .compile("\\"inheritsFrom\\"\\\\s*:\\\\s*\\"([^\\"]+)\\"").matcher(text);
                if (inherits.find()) result[0] = inherits.group(1).trim();
                java.util.regex.Matcher forgeLib = java.util.regex.Pattern
                        .compile("net\\\\.minecraftforge:forge:([0-9.]+)-([0-9.]+)").matcher(text);
                if (forgeLib.find()) {
                    if (result[0] == null || result[0].isEmpty()) result[0] = forgeLib.group(1);
                    result[1] = forgeLib.group(2);
                }
                if (result[0] != null || result[1] != null) return result;
            } catch (Exception ignored) {
                // try the next location
            }
        }
        return result;
    }
'''

last = text.rstrip().rfind("}")
text = text[:last] + helper + "}\n"
path.write_text(text, encoding="utf-8")
print("patched")
