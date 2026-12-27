"""Writes `src/runtime.ay` from `runtime/astry.c`"""

from pathlib import Path

root = Path(__file__).resolve().parent.parent
lines = (root / "runtime/astry.c").read_text().splitlines()
quoted = [line.replace("\\", "\\\\").replace('"', '\\"') for line in lines]
body = ",\n".join(f'    "{line}"' for line in quoted)
(root / "src/runtime.ay").write_text(
    f"pub const RUNTIME str[{len(lines)}] = [\n{body}\n]\n"
)
