"""Strict zip validation: declared vs actual sizes, CRC, and class-file magic.

CurseForge rejected OptiForge-Reforged-1.2.0-mc26.3.jar with "failed processing ... obfuscated code or corrupt files".
Before blaming their scanner, check whether the per-version jar really is a well-formed archive in the strict sense:
a declared-size or CRC mismatch is exactly the kind of thing that makes a scanner call a jar corrupt.
"""

import sys
import zipfile

paths = sys.argv[1:] or [
    r"dist\cf\OptiForge-Reforged-1.2.0+mc26.3.jar",
    r"build\libs\OptiForge-1.2.0.jar",
]

for path in paths:
    print("===", path)
    bad = 0
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            data = archive.read(info.filename)
            if len(data) != info.file_size:
                print("  SIZE MISMATCH", info.filename, "declared", info.file_size, "actual", len(data))
                bad += 1
            if info.CRC != (zipfile.crc32(data) & 0xFFFFFFFF):
                print("  CRC MISMATCH", info.filename)
                bad += 1
            if info.filename.endswith(".class") and len(data) >= 8 and data[:4] != b"\xca\xfe\xba\xbe":
                print("  BAD CLASS MAGIC", info.filename)
                bad += 1
        print("  entries", len(archive.infolist()), "bad", bad)
