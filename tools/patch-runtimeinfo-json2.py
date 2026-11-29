"""Broaden the version-json lookup: use --gameDir and %APPDATA%\.minecraft as roots too."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\RuntimeInfo.java")
text = path.read_text(encoding="utf-8")

old_call = '''        if (mc.isEmpty() || forge.isEmpty()) {
            String[] fromJson = versionsFromJson(fallbackGameDir, versionArg);'''
new_call = '''        if (mc.isEmpty() || forge.isEmpty()) {
            Path argGameDirForJson = null;
            String rawGameDir = args.get("gameDir");
            if (rawGameDir != null && !rawGameDir.trim().isEmpty()) {
                try {
                    argGameDirForJson = Paths.get(rawGameDir);
                } catch (RuntimeException ignored) {
                    // keep it null
                }
            }
            String[] fromJson = versionsFromJson(fallbackGameDir, argGameDirForJson, versionArg);'''
if old_call not in text:
    raise SystemExit("call anchor missing")
text = text.replace(old_call, new_call, 1)

old_sig = "    private static String[] versionsFromJson(Path fallbackGameDir, String versionId) {"
new_sig = "    private static String[] versionsFromJson(Path fallbackGameDir, Path argGameDir, String versionId) {"
if old_sig not in text:
    raise SystemExit("signature missing")
text = text.replace(old_sig, new_sig, 1)

old_body = '''        if (fallbackGameDir != null) {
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
        }'''
new_body = '''        for (Path root : new Path[] { argGameDir, fallbackGameDir }) {
            if (root == null) continue;
            candidates.add(root.resolve("versions").resolve(versionId).resolve(versionId + ".json"));
            candidates.add(root.resolve(versionId + ".json"));
            Path parent = root.getParent();
            if (parent != null) {
                candidates.add(parent.resolve("versions").resolve(versionId).resolve(versionId + ".json"));
                Path grand = parent.getParent();
                if (grand != null) {
                    candidates.add(grand.resolve("versions").resolve(versionId).resolve(versionId + ".json"));
                }
            }
        }
        // The launcher root is not always ~/.minecraft (on Windows it is usually %APPDATA%\\.minecraft).
        java.util.List<Path> homes = new java.util.ArrayList<>();
        String appData = System.getenv("APPDATA");
        if (appData != null && !appData.isEmpty()) homes.add(java.nio.file.Paths.get(appData, ".minecraft"));
        String userHome = System.getProperty("user.home", "");
        if (!userHome.isEmpty()) homes.add(java.nio.file.Paths.get(userHome, ".minecraft"));
        for (Path home : homes) {
            candidates.add(home.resolve("versions").resolve(versionId).resolve(versionId + ".json"));
        }'''
if old_body not in text:
    raise SystemExit("body anchor missing")
text = text.replace(old_body, new_body, 1)
path.write_text(text, encoding="utf-8")
print("patched")
