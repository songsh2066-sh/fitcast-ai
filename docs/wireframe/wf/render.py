"""와이어프레임 프레임을 PNG로 저장한다.

사용법: python3 render.py <출력 폴더> [배율] [프레임ID ...]
- 주석 번호가 있는 화면은 <id>.png(번호 있음)와 <id>_clean.png(번호 없음) 두 장을 만든다.
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
scale = float(sys.argv[2]) if len(sys.argv) > 2 else 2
only = set(sys.argv[3:])
page_url = (Path(__file__).parent / "index.html").resolve().as_uri()

with sync_playwright() as p:
    b = p.chromium.launch()
    for annot in ("1", "0"):
        pg = b.new_page(viewport={"width": 1500, "height": 1000}, device_scale_factor=scale)
        pg.goto(f"{page_url}?annot={annot}")
        pg.wait_for_selector("body[data-ready='1']")
        ids = pg.eval_on_selector_all(".frame", "els => els.map(e => e.id)")
        annotated = set(pg.evaluate("FRAMES.filter(f => f.annot).map(f => f.id)"))
        for fid in ids:
            if only and fid not in only:
                continue
            if annot == "1" and fid not in annotated:
                continue
            name = fid if (annot == "1" or fid not in annotated) else f"{fid}_clean"
            pg.locator(f"#{fid}").screenshot(path=str(out / f"{name}.png"))
            print("saved", name)
        pg.close()
    b.close()
