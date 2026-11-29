import kynarain.cn.optiforge.RuntimeInfo;

/** Calls RuntimeInfo.fromLaunchArguments the way the service does, with a synthetic sun.java.command. */
public final class RuntimeInfoProbe {
    public static void main(String[] args) {
        String command = args.length > 0 ? args[0]
                : "cpw.mods.modlauncher.Launcher --launchTarget forge_client --version 26.3-Forge-pretest"
                + " --gameDir C:\\Users\\kynar\\AppData\\Roaming\\.minecraft";
        System.setProperty("sun.java.command", command);
        RuntimeInfo info = RuntimeInfo.fromLaunchArguments(null);
        System.out.println("mc=" + info.mcVersion + " forge=" + info.forgeVersion
                + " source=" + info.source + " problem=" + info.problem);
    }
}