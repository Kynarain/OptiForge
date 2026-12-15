"""Second shim: vanilla PacketProcessor$ListenerAndPacket must declare NeoForge's QueuedPacket."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\src\main\java\kynarain\cn\optiforge\CompatFixes.java")
text = path.read_text(encoding="utf-8")

old = """        missing.removeAll(direct);"""
new = """        // Structural shims OptiFine 26.3 pre3+ relies on: its PacketProcessor patch casts every queued item to
        // QueuedPacket and calls handle(). Vanilla's PacketProcessor$ListenerAndPacket already has handle(), so the
        // interface only has to be declared (measured: ClassCastException at PacketProcessor.processQueuedPackets).
        if ("net.minecraft.network.PacketProcessor$ListenerAndPacket".equals(dottedClassName)) {
            missing.add("net/neoforged/neoforge/network/handling/QueuedPacket");
        }
        missing.removeAll(direct);"""
if old not in text:
    raise SystemExit("anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched")
