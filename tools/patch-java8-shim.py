"""Make the new shim code Java 8 compatible for the oldml artifact (ASM InsnList iteration, InputStream.readAllBytes)."""

from pathlib import Path

root = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge")

p = root / "CompatFixes.java"
t = p.read_text(encoding="utf-8")
t = t.replace("for (AbstractInsnNode instruction : method.instructions)",
              "for (AbstractInsnNode instruction : method.instructions.toArray())")
p.write_text(t, encoding="utf-8")

p = root / "ForgeOverlay.java"
t = p.read_text(encoding="utf-8")
t = t.replace("for (AbstractInsnNode insn : m.instructions)",
              "for (AbstractInsnNode insn : m.instructions.toArray())")
t = t.replace("for (AbstractInsnNode insn : source.instructions)",
              "for (AbstractInsnNode insn : source.instructions.toArray())")
p.write_text(t, encoding="utf-8")

p = root / "NeoInterfaceIndex.java"
t = p.read_text(encoding="utf-8")
t = t.replace("new ClassReader(in.readAllBytes())", "new ClassReader(J8.readAll(in))")
p.write_text(t, encoding="utf-8")
print("patched")
