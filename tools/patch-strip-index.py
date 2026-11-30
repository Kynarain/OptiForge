"""index.txt lists table ids ("1.21"), not file names, so dropping the table must also drop its id line."""

from pathlib import Path

path = Path(r"I:\mods\OptiForge\tools\strip-mappings.py")
text = path.read_text(encoding="utf-8")

old = '''        if info.filename == args.index:
            lines = [line for line in data.decode("utf-8", "replace").splitlines()
                     if line.split("\\t")[0].strip() and Path(line.split("\\t")[0].strip()).name not in stripped_names]
            data = ("\\n".join(lines) + "\\n").encode("utf-8")'''
new = '''        if info.filename == args.index:
            # index.txt lists table ids such as "1.21", which are the names without their "-srg-to-official.tsv" tail.
            dropped_ids = {name.replace("-srg-to-official.tsv", "").replace("-srg-renumber.tsv", "")
                           for name in stripped_names}
            lines = []
            for line in data.decode("utf-8", "replace").splitlines():
                key = line.split("\\t")[0].strip()
                if not key:
                    continue
                if key in dropped_ids or Path(key).name in stripped_names:
                    continue
                lines.append(line)
            data = ("\\n".join(lines) + "\\n").encode("utf-8")'''
if old not in text:
    raise SystemExit("index rewrite anchor missing")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("patched strip-mappings.py")
