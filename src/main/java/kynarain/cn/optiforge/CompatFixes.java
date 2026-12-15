package kynarain.cn.optiforge;

import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.AbstractInsnNode;
import org.objectweb.asm.tree.FieldInsnNode;
import org.objectweb.asm.tree.InsnNode;
import org.objectweb.asm.tree.ClassNode;
import org.objectweb.asm.tree.MethodInsnNode;
import org.objectweb.asm.tree.MethodNode;

/**
 * Small, surgical rewrites of the prepared classes where an OptiFine patch assumes vanilla input.
 *
 * <p>Measured on Forge 51.0.33: Forge registers its own core shaders under names that already carry a
 * namespace ({@code forge:rendertype_entity_unlit_translucent}). OptiFine's added
 * {@code ShaderInstance.getOrCreate} builds the {@code ResourceLocation} with
 * {@code ResourceLocation.withDefaultNamespace(name)}, which rejects that string - the launch died with
 *
 * <pre>
 * ResourceLocationException: Non [a-z0-9/._-] character in path of location:
 *     minecraft:forge:rendertype_entity_unlit_translucent
 *   at ShaderInstance.getOrCreate
 *   at ForgeHooksClient$ClientEvents.registerShaders
 * </pre>
 *
 * <p>{@code ResourceLocation.parse(String)} accepts both forms: an unprefixed name resolves to
 * {@code minecraft:<name>} exactly as before, and a prefixed one keeps its namespace. Vanilla call
 * sites never pass a colon, so the rewrite is behaviour-preserving for them.
 */
public final class CompatFixes {

    private static final String RESOURCE_LOCATION = "net/minecraft/resources/ResourceLocation";
    private static final String BLOCK_MODEL_PART = "BlockModelPart";
    private static final String AO_WITH_ARGS =
            "(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/client/renderer/RenderType;)Z";

    /** Set when OptiFine's reflective call cannot match the running Forge's method arity. */
    static volatile boolean bypassNameplateEvent;

    private CompatFixes() {
    }

    /** @return bytes with the known-incompatible calls rewritten, or the input when there is nothing to do */
    public static byte[] apply(byte[] classBytes, String dottedClassName) {
        return apply(classBytes, dottedClassName, false);
    }

    /**
     * @param modernWindow true on MC 26.x, where Forge's
     *                     {@code ImmediateWindowHandler.setupMinecraftWindow} gained a fifth parameter
     *                     ({@code Supplier<Object>}) that OptiFine's reflection call does not pass -
     *                     measured: "wrong number of arguments: 4 expected: 5" from
     *                     {@code Reflector.callLong} inside {@code Window.<init>}
     */
    public static byte[] apply(byte[] classBytes, String dottedClassName, boolean modernWindow) {
        ClassNode node = new ClassNode();
        new org.objectweb.asm.ClassReader(classBytes).accept(node, 0);

        int rewritten = 0;
        int ambient = 0;
        int window = 0;
        for (MethodNode method : node.methods) {
            for (AbstractInsnNode instruction : method.instructions.toArray()) {
                if (!(instruction instanceof MethodInsnNode)) continue;
                MethodInsnNode call = (MethodInsnNode) instruction;
                // Rule 1: OptiFine's own ShaderInstance cache passes namespaced shader names to
                // ResourceLocation.withDefaultNamespace, which rejects them (Forge registers
                // 'forge:rendertype_*'). parse() accepts both forms.
                if (instruction.getOpcode() == Opcodes.INVOKESTATIC
                        && dottedClassName.equals("net.minecraft.client.renderer.ShaderInstance")
                        && RESOURCE_LOCATION.equals(call.owner)
                        && "withDefaultNamespace".equals(call.name)) {
                    call.name = "parse";
                    call.itf = false;
                    rewritten++;
                    continue;
                }
                // Rule 2: OptiFine 1.21.6 was built against an API that has
                // BlockModelPart.useAmbientOcclusion(BlockState, RenderType); Forge's interface has the
                // no-argument form only. Measured: NoSuchMethodError at ModelBlockRenderer.renderModel
                // once a world loads. Drop the two arguments and call the no-argument form - the receiver
                // is already underneath them on the stack.
                if (call.name.equals("useAmbientOcclusion")
                        && AO_WITH_ARGS.equals(call.desc)
                        && call.owner.endsWith(BLOCK_MODEL_PART)) {
                    method.instructions.insertBefore(instruction, new InsnNode(Opcodes.POP));
                    method.instructions.insertBefore(instruction, new InsnNode(Opcodes.POP));
                    call.desc = "()Z";
                    call.itf = call.getOpcode() == Opcodes.INVOKEINTERFACE;
                    ambient++;
                }
            }
        }
        if (modernWindow) {
            window = bypassImmediateWindowHandler(node, dottedClassName);
        }
        if (bypassNameplateEvent && dottedClassName.equals("net.minecraft.client.renderer.entity.EntityRenderer")) {
            window += bypassNameplateEvent(node);
        }
        // OptiFine 26.3 walks every resource pack and turns a PathPackResources root into a File; a mod pack is
        // backed by a jar (ZipPath) there, so Path.toFile() throws UnsupportedOperationException during
        // ReloadableResourceManager.createReload (measured: net.optifine.util.ResUtils.collectFiles ->
        // jdk.nio.zipfs.ZipPath.toFile). The method already returns an empty array when the File is null, so the
        // zip-backed root is turned into null and the scan simply skips that pack.
        if (dottedClassName.equals("net.optifine.util.ResUtils")) {
            window += neutraliseZipPathToFile(node);
        }
        // OptiFine 26.3 K3_pre3+ is compiled against NeoForge: its patches call interface defaults like
        // ILivingEntityExtension.super.jumpInFluid(...) from game classes, relying on NeoForge's own patches having
        // added that interface. Applied to vanilla bytes the JVM rejects the class with "VerifyError: Bad
        // invokespecial instruction: interface method to invoke is not in a direct superinterface", so add the
        // interface the call names. Measured on pre3: exactly one class (Mob) needs it.
        int shimmed = addMissingSuperinterfaces(node, dottedClassName);
        if (rewritten == 0 && ambient == 0 && window == 0 && shimmed == 0) return classBytes;
        if (rewritten > 0) {
            System.out.println("[OptiForge] compat fix in " + dottedClassName
                    + ": withDefaultNamespace -> parse x" + rewritten);
        }
        if (window > 0) {
            System.out.println("[OptiForge] compat fix in " + dottedClassName + ": bypassed "
                    + "ImmediateWindowHandler.setupMinecraftWindow (arity changed on 26.x) x" + window);
        }
        if (ambient > 0) {
            System.out.println("[OptiForge] compat fix in " + dottedClassName
                    + ": useAmbientOcclusion(state,type) -> () x" + ambient);
        }
        org.objectweb.asm.ClassWriter writer = new org.objectweb.asm.ClassWriter(0);
        node.accept(writer);
        return writer.toByteArray();
    }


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
            for (AbstractInsnNode instruction : method.instructions.toArray()) {
                if (!(instruction instanceof MethodInsnNode)) continue;
                MethodInsnNode call = (MethodInsnNode) instruction;
                if (call.getOpcode() != Opcodes.INVOKESPECIAL || !call.itf) continue;
                if (call.owner.startsWith("net/neoforged/")) missing.add(call.owner);
            }
        }
        // Structural shims OptiFine 26.3 pre3+ relies on: its PacketProcessor patch casts every queued item to
        // QueuedPacket and calls handle(). Vanilla's PacketProcessor$ListenerAndPacket already has handle(), so the
        // interface only has to be declared (measured: ClassCastException at PacketProcessor.processQueuedPackets).
        if ("net.minecraft.network.PacketProcessor$ListenerAndPacket".equals(dottedClassName)) {
            missing.add("net/neoforged/neoforge/network/handling/QueuedPacket");
        }
        missing.removeAll(direct);
        for (String itf : missing) {
            node.interfaces.add(itf);
            System.out.println("[OptiForge] neoforge shim in " + dottedClassName + ": added " + itf);
        }
        return missing.size();
    }

    /**
     * Makes the reflective {@code ImmediateWindowHandler.setupMinecraftWindow} call return 0.
     *
     * <p>The call site pushes the ReflectorMethod, asks {@code exists()}, and branches into OptiFine's own
     * early-window path. Faking the answer keeps the branch guard intact but sends control down the
     * vanilla window creation instead, which is what works on Forge 26 - there the reflective call would
     * need a fifth argument OptiFine never supplies.
     *
     * @return number of call sites rewritten
     */
    private static int bypassImmediateWindowHandler(ClassNode node, String dottedClassName) {
        if (!dottedClassName.equals("com.mojang.blaze3d.platform.Window")) return 0;
        int changed = 0;
        for (MethodNode method : node.methods) {
            boolean afterSetupField = false;
            for (AbstractInsnNode instruction : method.instructions.toArray()) {
                if (instruction instanceof FieldInsnNode
                        && ((FieldInsnNode) instruction).owner.equals("net/optifine/reflect/Reflector")
                        && ((FieldInsnNode) instruction).name.startsWith("ImmediateWindowHandler")) {
                    FieldInsnNode field = (FieldInsnNode) instruction;
                    afterSetupField = true;
                    continue;
                }
                if (!afterSetupField) continue;
                if (instruction instanceof MethodInsnNode
                        && "net/optifine/reflect/ReflectorMethod".equals(((MethodInsnNode) instruction).owner)
                        && "callLong".equals(((MethodInsnNode) instruction).name)
                        && "([Ljava/lang/Object;)J".equals(((MethodInsnNode) instruction).desc)) {
                    MethodInsnNode call = (MethodInsnNode) instruction;
                    // Four arguments are supplied, Forge 26's method wants five. Return 0 instead of
                    // invoking it: Window stores the result and only uses it when it is non-zero, so 0 sends
                    // control down the vanilla window creation (measured layout: callLong -> lstore 8 ->
                    // if (handle != 0) { this.handle = handle; }).
                    method.instructions.insertBefore(instruction, new InsnNode(Opcodes.POP));
                    method.instructions.insertBefore(instruction, new InsnNode(Opcodes.POP));
                    method.instructions.set(instruction, new InsnNode(Opcodes.LCONST_0));
                    changed++;
                    afterSetupField = false;
                }
            }
        }
        return changed;
    }

    /**
     * Makes {@code Reflector.ForgeEventFactoryClient_fireRenderNameTagEvent.exists()} answer false.
     *
     * <p>Measured on 26.1.2: OptiFine passes six arguments, Forge's method takes five, so {@code exists()} is
     * true while the call returns null and {@code EntityRenderer.submitNameDisplay} throws
     * "NullPointerException: renderNameplateEvent is null". Skipping the block keeps the vanilla nameplate
     * path, whose state (show flag and text) is already computed just before it.
     */
    private static int bypassNameplateEvent(ClassNode node) {
        int changed = 0;
        for (MethodNode method : node.methods) {
            boolean afterField = false;
            for (AbstractInsnNode instruction : method.instructions.toArray()) {
                if (instruction instanceof FieldInsnNode
                        && "net/optifine/reflect/Reflector".equals(((FieldInsnNode) instruction).owner)
                        && ((FieldInsnNode) instruction).name.contains("fireRenderNameTagEvent")) {
                    afterField = true;
                    continue;
                }
                if (!afterField) continue;
                if (instruction instanceof MethodInsnNode
                        && "exists".equals(((MethodInsnNode) instruction).name)) {
                    method.instructions.insertBefore(instruction, new InsnNode(Opcodes.POP));
                    method.instructions.set(instruction, new InsnNode(Opcodes.ICONST_0));
                    changed++;
                    afterField = false;
                }
            }
        }
        if (changed > 0) {
            System.out.println("[OptiForge] bypassed the nameplate event reflector (arity mismatch) x" + changed);
        }
        return changed;
    }
    /**
     * Replaces {@code Path.toFile()} with a call to {@link #toFileOrNull(Path)} inside
     * {@code net.optifine.util.ResUtils}.
     *
     * <p>Why: on 26.3 OptiFine resolves resource-pack roots to a {@code File} and only supports the default
     * filesystem. A mod resource pack is a jar, so its root is a {@code ZipPath} and {@code toFile()} throws
     * {@code UnsupportedOperationException}, killing the launch during the first resource reload. The patched
     * method already treats a null File as "nothing in this pack", which is the correct answer for a zip root.
     *
     * @return number of call sites rewritten
     */
    private static int neutraliseZipPathToFile(ClassNode node) {
        int changed = 0;
        for (MethodNode method : node.methods) {
            for (AbstractInsnNode instruction : method.instructions.toArray()) {
                if (!(instruction instanceof MethodInsnNode)) continue;
                MethodInsnNode call = (MethodInsnNode) instruction;
                if (!"java/nio/file/Path".equals(call.owner) || !"toFile".equals(call.name)) continue;
                MethodInsnNode replacement = new MethodInsnNode(Opcodes.INVOKESTATIC,
                        "kynarain/cn/optiforge/CompatFixes", "toFileOrNull",
                        "(Ljava/nio/file/Path;)Ljava/io/File;", false);
                method.instructions.set(instruction, replacement);
                changed++;
            }
        }
        return changed;
    }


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

    /**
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
    }

    /** Returns the {@code File} behind {@code path}, or null when the path is not on the default filesystem. */
    public static java.io.File toFileOrNull(java.nio.file.Path path) {
        if (path == null) return null;
        try {
            if (!java.nio.file.FileSystems.getDefault().equals(path.getFileSystem())) return null;
            return path.toFile();
        } catch (RuntimeException unsupported) {
            return null;
        }
    }

    /**
     * Compat pass for OptiFine's own classes, which are staged into the generated mod jar rather than transformed as
     * game classes. Only the rules that are known to be needed there are applied.
     *
     * @param classBytes raw bytes from the OptiFine jar (already namespace-remapped)
     * @param dottedName the class's dotted binary name
     * @return the bytes to stage
     */
    public static byte[] applyToOwnClass(byte[] classBytes, String dottedName) {
        ClassNode node = new ClassNode();
        new org.objectweb.asm.ClassReader(classBytes).accept(node, 0);
        int changed = 0;
        if ("net.optifine.util.ResUtils".equals(dottedName)) {
            changed += neutraliseZipPathToFile(node);
        }
        // Opt-in diagnostic for "OptiFine GUI buttons do nothing" reports: shows whether the click even reaches
        // OptiFine's interface default and how many buttons it sees.
        if (guiDebugEnabled() && "net.optifine.gui.IGuiScreenOF".equals(dottedName)) {
            changed += instrumentGuiClick(node);
        }
        if (changed == 0) return classBytes;
        System.out.println("[OptiForge] own-class pass in " + dottedName + ": " + changed + " edit(s)");
        org.objectweb.asm.ClassWriter writer = new org.objectweb.asm.ClassWriter(0);
        node.accept(writer);
        return writer.toByteArray();
    }
}
