"""Fix the overlay insertion: compute the Forge client jar inside the build method."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\OptifinePack.java")
text = path.read_text(encoding="utf-8")

old = """        if (mcVersion != null && mcVersion.startsWith("26.") && !forgeClients.isEmpty()) {
            int merged = 0;
            Map<String, byte[]> updates = new LinkedHashMap<>();
            try (ZipFile forgeZip = new ZipFile(forgeClients.get(0).toFile())) {"""
new = """        List<Path> forgeJars = findForgeClientJars(gameDir, mcVersion, forgeVersion);
        if (mcVersion != null && mcVersion.startsWith("26.") && !forgeJars.isEmpty()) {
            int merged = 0;
            Map<String, byte[]> updates = new LinkedHashMap<>();
            try (ZipFile forgeZip = new ZipFile(forgeJars.get(0).toFile())) {"""
if old not in text:
    raise SystemExit("overlay call anchor missing")
text = text.replace(old, new, 1)

helper = '''
    /** Locates {@code forge-<mc>-<forge>-client.jar}: game dir libraries, its parents, then the launch classpath. */
    private static List<Path> findForgeClientJars(Path gameDir, String mc, String forge) {
        List<Path> found = new ArrayList<>();
        if (J8.isBlank(mc) || J8.isBlank(forge)) return found;
        String tag = mc + "-" + forge;
        String fileName = "forge-" + tag + "-client.jar";
        Path cursor = gameDir;
        for (int depth = 0; depth < 3 && cursor != null; depth++) {
            Path candidate = cursor.resolve("libraries").resolve("net").resolve("minecraftforge")
                    .resolve("forge").resolve(tag).resolve(fileName);
            if (Files.isRegularFile(candidate)) found.add(candidate);
            cursor = cursor.getParent();
        }
        for (String entry : System.getProperty("java.class.path", "").split(java.io.File.pathSeparator)) {
            if (J8.isBlank(entry)) continue;
            try {
                Path candidate = Paths.get(entry);
                if (candidate.getFileName() != null && candidate.getFileName().toString().equals(fileName)
                        && Files.isRegularFile(candidate)) {
                    found.add(candidate);
                }
            } catch (RuntimeException ignored) {
                // not a path entry
            }
        }
        return found;
    }

'''
anchor = "    private static OptifinePack loadFromCache("
if anchor not in text:
    raise SystemExit("helper anchor missing")
text = text.replace(anchor, helper + anchor, 1)
path.write_text(text, encoding="utf-8")
print("patched")
