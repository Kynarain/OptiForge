import java.nio.file.*;
import java.util.zip.*;
import kynarain.cn.optiforge.CompatFixes;

public final class GuiPatchProbe {
    public static void main(String[] args) throws Exception {
        System.setProperty("optiforge.debugGui", "true");
        try (ZipFile zip = new ZipFile(args[0])) {
            ZipEntry entry = zip.getEntry("srg/net/optifine/gui/IGuiScreenOF.class");
            if (entry == null) entry = zip.getEntry("net/optifine/gui/IGuiScreenOF.class");
            byte[] bytes;
            try (var in = zip.getInputStream(entry)) { bytes = in.readAllBytes(); }
            byte[] patched = CompatFixes.applyToOwnClass(bytes, "net.optifine.gui.IGuiScreenOF");
            Files.write(Path.of(args[1]), patched);
            System.out.println("in=" + bytes.length + " out=" + patched.length + " changed=" + (bytes.length != patched.length));
        }
    }
}