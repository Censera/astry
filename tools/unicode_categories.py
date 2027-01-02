from pathlib import Path
from unicodedata import category, unidata_version

if unidata_version != "16.0.0":
    raise SystemExit("Use Python with Unicode 16.0.0")

entries = []
previous = None
for code in range(0x110000):
    char = chr(code)
    kind = category(char)
    value = 1 if kind == "Nd" else 2 if kind.startswith("L") else 0
    if char.isupper():
        value |= 4
    if char.islower():
        value |= 8
    if value != previous:
        entries.append(hex((code << 4) | value))
        previous = value

path = Path(__file__).resolve().parents[1] / "std/utf8.ay"
source = path.read_text().split("\nconst CATEGORY_COUNT ", 1)[0].rstrip()
lines = [", ".join(entries[i:i + 9]) for i in range(0, len(entries), 9)]
table = ",\n    ".join(lines)
path.write_text(f"{source}\n\nconst CATEGORY_COUNT usize = {len(entries)}\nconst CATEGORIES u32[CATEGORY_COUNT] = [\n    {table}\n]\n")
