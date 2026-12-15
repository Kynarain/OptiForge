"""Metadata for 1.5.0: OptiFine 26.3 HD_U_K3 (stable) on Forge 66.1.9 via the NeoForge shim."""

from pathlib import Path

root = Path(r"I:\mods\OptiForge")

# matrix: add the K3 row (keep the pre2 row)
matrix = root / "data" / "optifine-forge-matrix.csv"
lines = matrix.read_text(encoding="utf-8").splitlines(True)
line = "26.3,OptiFine_26.3_HD_U_K3.jar,HD_U,K3,Forge 66.1.9,true,66.1.9\n"
if line not in lines:
    lines.append(line)
    lines.sort()
    matrix.write_text("".join(lines), encoding="utf-8")
    print("matrix: +K3 row")

# bundle: 26.3 now targets the K3 stable build
bundle = root / "tools" / "make-cf-bundle.ps1"
text = bundle.read_text(encoding="utf-8")
t = text.replace("of = '26.3 HD_U_K3_pre2'", "of = '26.3 HD_U_K3'")
bundle.write_text(t, encoding="utf-8")

# description: 26.3 verified with K3
desc = root / "dist" / "curseforge-description.md"
d = desc.read_text(encoding="utf-8")
d = d.replace("26.3 用 OptiFine `HD_U_K3_pre2` 进世界验证（Forge 66.1.9、Java 25）",
              "26.3 用 OptiFine `HD_U_K3` 正式版进世界验证（Forge 66.1.9、Java 25）")
d = d.replace("with OptiFine `HD_U_K3_pre2`", "with OptiFine `HD_U_K3`")
desc.write_text(d, encoding="utf-8")

# version
g = root / "gradle.properties"
gt = g.read_text(encoding="utf-8").replace("mod_version_base=1.5.0", "mod_version_base=1.5.0")
g.write_text(gt, encoding="utf-8")
print("metadata updated")
