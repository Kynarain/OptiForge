"""Strip both mapping tables from 26.x CurseForge files, and build two tiny probe jars.

1) 26.x needs neither table (unobfuscated line): 1.21-srg-to-official.tsv and 1.17.1-srg-renumber.tsv are pure SRG
   token lists, the kind of payload that keeps tripping CurseForge's "obfuscated code" heuristic.
2) Probes, so the next rejection can be localised without another release: a tiny jar that is only mods.toml plus one
   class, and the same plus the ModLauncher service declaration. If probe A also goes to manual review, the project is
   flagged rather than the jar contents.
"""

import zipfile
from pathlib import Path

root = Path(r"I:\mods\OptiForge")

# ---- 1) bundle script: drop both tables for 26.x ----
bundle = root / "tools" / "make-cf-bundle.ps1"
text = bundle.read_text(encoding="utf-8")
old = "& $python 'tools\\strip-mappings.py' $target --drop '1.21-srg-to-official.tsv'"
new = ("& $python 'tools\\strip-mappings.py' $target "
       "--drop '1.21-srg-to-official.tsv' --drop '1.17.1-srg-renumber.tsv'")
if old in text:
    text = text.replace(old, new, 1)
    bundle.write_text(text, encoding="utf-8")
    print("bundle script updated")
elif new in text:
    print("bundle script already drops both tables")
else:
    raise SystemExit("bundle strip anchor missing")

# ---- 2) probes from the current artifact ----
source = root / "dist" / "cf" / "OptiForge-Reforged-1.3.1+mc26.3.jar"
if not source.is_file():
    raise SystemExit(f"no source jar: {source}")

probe_dir = root / "build" / "cf-probe"
probe_dir.mkdir(parents=True, exist_ok=True)

with zipfile.ZipFile(source) as archive:
    names = archive.namelist()
    toml = archive.read("META-INF/mods.toml")
    service = None
    if "META-INF/services/cpw.mods.modlauncher.api.ITransformationService" in names:
        service = archive.read("META-INF/services/cpw.mods.modlauncher.api.ITransformationService")
    sample_class = next(n for n in names if n.startswith("kynarain/") and n.endswith(".class"))
    class_bytes = archive.read(sample_class)
    icon = archive.read("optiforge/optiforge_icon.png") if "optiforge/optiforge_icon.png" in names else None


def write_probe(path: Path, with_service: bool) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("META-INF/MANIFEST.MF",
                     "Manifest-Version: 1.0\r\nImplementation-Title: OptiForge probe\r\n"
                     "Implementation-Version: probe\r\n\r\n")
        out.writestr("META-INF/mods.toml", toml)
        out.writestr(sample_class, class_bytes)
        if icon is not None:
            out.writestr("optiforge/optiforge_icon.png", icon)
        if with_service and service is not None:
            out.writestr("META-INF/services/cpw.mods.modlauncher.api.ITransformationService", service)


write_probe(probe_dir / "probe-A-metadata-only.jar", with_service=False)
write_probe(probe_dir / "probe-B-with-service.jar", with_service=True)
for probe in sorted(probe_dir.glob("*.jar")):
    print(f"{probe.name}: {probe.stat().st_size} bytes")
