"""Strip an unused mapping table from a per-version CurseForge jar.

Why: CurseForge kept putting the 26.3 file under manual review with "obfuscated code or corrupt files" even after the
jar gained META-INF/mods.toml. The largest entry by far is optiforge/mappings/1.21-srg-to-official.tsv - 1.89 MB of SRG
tokens (f_12345_, m_231_) that a scanner can easily read as obfuscated identifiers. 26.x runs unobfuscated and never
consults that table, so shipping it there is pure risk.

The helper rewrites the archive entry by entry (never .NET ZipArchive Update), drops the named table, and rewrites
optiforge/mappings/index.txt so the runtime does not later look for a file that is not there.

Usage:
  python tools/strip-mappings.py <jar> --drop 1.21-srg-to-official.tsv [--dry-run]
"""

import argparse
import sys
import zipfile
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("jar")
parser.add_argument("--drop", action="append", default=[])
parser.add_argument("--index", default="optiforge/mappings/index.txt")
parser.add_argument("--dry-run", action="store_true")
args = parser.parse_args()

jar = Path(args.jar)
if not jar.is_file():
    sys.exit(f"no such jar: {jar}")

drops = {f"optiforge/mappings/{name}" for name in args.drop}

with zipfile.ZipFile(jar) as archive:
    entries = [(info, archive.read(info.filename)) for info in archive.infolist()]

kept = 0
removed = []
for info, data in entries:
    if info.filename in drops:
        removed.append(info.filename)
    else:
        kept += 1

if not removed:
    print(f"{jar.name}: nothing dropped (already slim)")
    sys.exit(0)

if args.dry_run:
    print(f"{jar.name}: would drop {removed}, entries {len(entries)} -> {kept}")
    sys.exit(0)

stripped_names = {Path(name).name for name in removed}
out = jar.with_suffix(".slim.jar")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as target:
    for info, data in entries:
        if info.filename in drops:
            continue
        if info.filename == args.index:
            # index.txt lists table ids such as "1.21", which are the names without their "-srg-to-official.tsv" tail.
            dropped_ids = {name.replace("-srg-to-official.tsv", "").replace("-srg-renumber.tsv", "")
                           for name in stripped_names}
            lines = []
            for line in data.decode("utf-8", "replace").splitlines():
                key = line.split("\t")[0].strip()
                if not key:
                    continue
                if key in dropped_ids or Path(key).name in stripped_names or (key + ".tsv") in stripped_names:
                    continue
                lines.append(line)
            data = ("\n".join(lines) + "\n").encode("utf-8")
        item = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        item.compress_type = zipfile.ZIP_DEFLATED
        item.external_attr = info.external_attr
        target.writestr(item, data)

before, after = jar.stat().st_size, out.stat().st_size
out.replace(jar)
print(f"{jar.name}: dropped {', '.join(removed)}; {before} -> {after} bytes, entries {len(entries)} -> {kept}")
