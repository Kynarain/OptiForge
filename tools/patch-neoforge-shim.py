"""NeoForge shim for OptiFine 26.3 K3_pre3+.

pre3 is compiled against a NeoForge runtime: its patches call interface defaults such as
{@code ILivingEntityExtension.super.jumpInFluid(FluidType)} from game classes, and only compile because NeoForge's own
patches add those interfaces to LivingEntity/Mob. Applied to vanilla bytes, the JVM rejects the class with
"VerifyError: Bad invokespecial instruction: interface method to invoke is not in a direct superinterface".

Two pieces:
  1. CompatFixes.apply gains a generic pass that adds the interface named by any such invokespecial to the class.
  2. writeOwnClasses stages the NeoForge API classes OptiFine bundles under notch/ or srg/ as net/neoforged/**.
"""

from pathlib import Path

compat = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\CompatFixes.java")
text = compat.read_text(encoding="utf-8")

old = """        if (rewritten == 0 && ambient == 0 && window == 0) return classBytes;"""
new = """        // OptiFine 26.3 K3_pre3+ is compiled against NeoForge: its patches call interface defaults like
        // ILivingEntityExtension.super.jumpInFluid(...) from game classes, relying on NeoForge's own patches having
        // added that interface. Applied to vanilla bytes the JVM rejects the class with "VerifyError: Bad
        // invokespecial instruction: interface method to invoke is not in a direct superinterface", so add the
        // interface the call names. Measured on pre3: exactly one class (Mob) needs it.
        int shimmed = addMissingSuperinterfaces(node, dottedClassName);
        if (rewritten == 0 && ambient == 0 && window == 0 && shimmed == 0) return classBytes;"""
if old not in text:
    raise SystemExit("return anchor missing")
text = text.replace(old, new, 1)

helper = '''
    /**
     * Adds the interface named by an {@code invokespecial} interface call to the class' {@code implements} list when it
     * is missing - the shape OptiFine 26.3 pre3+ produces on a non-NeoForge runtime.
     *
     * @return number of interfaces added
     */
    private static int addMissingSuperinterfaces(ClassNode node, String dottedClassName) {
        java.util.Set<String> direct = new java.util.HashSet<>(node.interfaces);
        java.util.Set<String> missing = new java.util.LinkedHashSet<>();
        for (MethodNode method : node.methods) {
            for (AbstractInsnNode instruction : method.instructions) {
                if (!(instruction instanceof MethodInsnNode)) continue;
                MethodInsnNode call = (MethodInsnNode) instruction;
                if (call.getOpcode() != Opcodes.INVOKESPECIAL || !call.itf) continue;
                if (call.owner.startsWith("net/neoforged/")) missing.add(call.owner);
            }
        }
        missing.removeAll(direct);
        for (String itf : missing) {
            node.interfaces.add(itf);
            System.out.println("[OptiForge] neoforge shim in " + dottedClassName + ": added " + itf);
        }
        return missing.size();
    }

'''
anchor = "    /**\n     * Makes the reflective {@code ImmediateWindowHandler.setupMinecraftWindow} call return 0."
if anchor not in text:
    raise SystemExit("helper anchor missing")
text = text.replace(anchor, helper + anchor, 1)
compat.write_text(text, encoding="utf-8")

pack = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\OptifinePack.java")
ptext = pack.read_text(encoding="utf-8")

old_block = """                Path target = targetDir.resolve(relative.replace('/', java.io.File.separatorChar));
                Files.createDirectories(target.getParent());
                Files.write(target, bytes);
                written++;
            }
        }"""
new_block = """                // OptiFine 26.3 K3_pre3+ bundles the NeoForge API classes its patches were compiled against under
                // notch/ (and occasionally srg/). They must be present at runtime on Forge, where no NeoForge module
                // provides them; staged here as plain net/neoforged/** own classes.
                Path target = targetDir.resolve(relative.replace('/', java.io.File.separatorChar));
                Files.createDirectories(target.getParent());
                Files.write(target, bytes);
                written++;
            }
            int neo = 0;
            java.util.Enumeration<? extends ZipEntry> extras = zip.entries();
            while (extras.hasMoreElements()) {
                ZipEntry entry = extras.nextElement();
                String name = entry.getName();
                if (!name.startsWith("notch/net/neoforged/") && !name.startsWith("srg/net/neoforged/")) continue;
                if (!name.endsWith(".class")) continue;
                String relative = name.substring(name.indexOf("net/neoforged/"));
                Path target = targetDir.resolve(relative.replace('/', java.io.File.separatorChar));
                if (Files.exists(target)) continue;
                Files.createDirectories(target.getParent());
                byte[] bytes;
                try (InputStream in = zip.getInputStream(entry)) {
                    bytes = J8.readAll(in);
                }
                Files.write(target, bytes);
                neo++;
            }
            if (neo > 0) {
                notes.append("neoforge shim classes: ").append(neo).append('\\n');
            }
        }"""
if old_block not in ptext:
    raise SystemExit("own class block anchor missing")
ptext = ptext.replace(old_block, new_block, 1)
pack.write_text(ptext, encoding="utf-8")
print("patched")
