"""Add the Forge-typed modelDataManager field when only the NeoForge-typed one exists (fields with the same name but a
different descriptor are distinct in the JVM; the overlay's name-only de-duplication dropped Forge's)."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\ForgeOverlay.java")
text = path.read_text(encoding="utf-8")

old = """        for (FieldNode f : mine.fields) {
            if ("modelDataManager".equals(f.name)
                    && "Lnet/minecraftforge/client/model/data/ModelDataManager;".equals(f.desc)) {
                f.access &= ~Opcodes.ACC_FINAL;
            }
        }"""
new = """        String forgeDesc = "Lnet/minecraftforge/client/model/data/ModelDataManager;";
        boolean forgeField = false;
        for (FieldNode f : mine.fields) {
            if (!"modelDataManager".equals(f.name)) continue;
            f.access &= ~Opcodes.ACC_FINAL;
            if (forgeDesc.equals(f.desc)) forgeField = true;
        }
        if (!forgeField) {
            FieldNode added = new FieldNode(Opcodes.ACC_PRIVATE, "modelDataManager", forgeDesc, null, null);
            mine.fields.add(added);
        }"""
if old not in text:
    raise SystemExit("field anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched")
