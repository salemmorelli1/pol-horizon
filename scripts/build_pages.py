"""Build the same dashboard for local testing and GitHub Pages."""

from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "src/pol_horizon/web"
SITE = ROOT / "dist/site"
FILES = (
    "index.html",
    "snapshot.js",
    "coast.js",
    "controller.js",
    "app.js",
    "style.css",
    "mark.svg",
)


def build() -> None:
    SITE.mkdir(parents=True, exist_ok=True)
    extra = {p.name for p in SITE.iterdir()} - set(FILES) - {".nojekyll", ".git"}
    if extra:
        raise SystemExit(f"Remove unexpected build files before publishing: {sorted(extra)}")
    for name in FILES:
        copyfile(WEB / name, SITE / name)
    (SITE / ".nojekyll").write_bytes(b"# Static dashboard\n")
    print(f"Portable site ready in {SITE}")


if __name__ == "__main__":
    build()
