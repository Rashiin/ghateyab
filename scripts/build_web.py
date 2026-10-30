"""Bundle the factories, the runs and the font into one self-contained page: web/index.html."""
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))  # noqa: E731
    truth = load("data/truth.json")
    data = {
        "factories": load("data/factories.json"),
        # The page shows which merges are wrong, so it carries each item's true part id only.
        "truth": {"items": {i: {"part": t["part"]} for i, t in truth["items"].items()}},
        "summary": load("runs/summary.json"),
        "runs": {k: load(f"runs/{k}.json") for k in ("exact_text", "fuzzy_text", "ghateyab")},
        "stock": load("runs/stock.json"),
    }
    font = base64.b64encode((ROOT / "web/fonts/Vazirmatn.woff2").read_bytes()).decode()
    page = (ROOT / "web/template.html").read_text(encoding="utf-8")
    page = page.replace("/*FONT*/", font).replace("/*DATA*/", json.dumps(data, ensure_ascii=False))
    out = ROOT / "web/index.html"
    out.write_text(page, encoding="utf-8")
    print(f"{out} {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
