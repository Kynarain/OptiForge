"""Rewrite the 26.x Java warning: Java 27 does run 26.3; the reported crash was a JVM bug under experimental flags."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\JarGuide.java")
text = path.read_text(encoding="utf-8")

old_start = "        // 26.x targets Java 25."
start = text.index(old_start)
end_marker = "        if (!odd) return false;"
end = text.index(end_marker, start)

new = '''        // 26.x targets Java 25, but newer JVMs do run it (measured: Java 27 started 26.3 and joined a world). The one
        // fatal crash seen so far happened on Java 27 with -XX:+UseZGC -XX:+UseCompactObjectHeaders, i.e. a JVM
        // internals bug in an experimental configuration, not an incompatibility with the game. Say that precisely so
        // the message is actionable instead of telling people their working setup is broken.
        if (mcVersion != null && mcVersion.startsWith("26.") && java != 0 && java != 25) {
            odd = true;
            if (message.length() > 0) message.append("; ");
            message.append("Minecraft ").append(mcVersion).append(" officially targets Java 25 and this JVM is Java ")
                    .append(java).append(" - newer JVMs do run it, but an hs_err_pid crash was reported on Java 27")
                    .append(" with -XX:+UseZGC -XX:+UseCompactObjectHeaders; if you hit one, drop those experimental")
                    .append(" flags or use a Java 25 runtime");
        }
'''

text = text[:start] + new + text[end:]
path.write_text(text, encoding="utf-8")
print("rewritten")
