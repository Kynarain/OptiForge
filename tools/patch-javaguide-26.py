"""Warn loudly when a 26.x line runs on anything other than Java 25.

Measured: PCL launched 26.3 with Java 27 plus -XX:+UnlockExperimentalVMOptions -XX:+UseZGC
-XX:+UseCompactObjectHeaders and the JVM died natively after ~4 minutes in a world
(EXCEPTION_ACCESS_VIOLATION in StubRoutines::jbyte_disjoint_arraycopy_stub). Minecraft 26.x targets Java 25, so the
mismatch deserves a log line that names the fix.
"""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\JarGuide.java")
text = path.read_text(encoding="utf-8")

anchor = '''        if (!odd) return false;'''
addition = '''        // 26.x targets Java 25. Newer JVMs may start the game and then die natively (measured on Java 27 with ZGC and
        // compact object headers), so say so plainly instead of leaving the user with an hs_err file.
        if (mcVersion != null && mcVersion.startsWith("26.") && java != 0 && java != 25) {
            odd = true;
            if (message.length() > 0) message.append("; ");
            message.append("Minecraft ").append(mcVersion).append(" runs on Java 25 but this JVM is Java ")
                    .append(java).append(" - 26.x on newer JVMs has crashed natively (Java 27 with")
                    .append(" -XX:+UseZGC -XX:+UseCompactObjectHeaders), so point the launcher at a Java 25 runtime");
        }
        if (!odd) return false;'''
if anchor not in text:
    raise SystemExit("anchor missing")
text = text.replace(anchor, addition, 1)
path.write_text(text, encoding="utf-8")
print("patched")
