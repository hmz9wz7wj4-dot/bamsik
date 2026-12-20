"""data/videos.json -> index.html 의 '영상 속 밤식이 템' 구역(#videos)을 다시 만든다.

상품 이름·사진·가격·표시(실사용/추천)는 index.html 카테고리 목록의 같은 링크 행에서 가져온다.
[밤식이 실사용] 이 아닌 링크나 목록에 없는 링크는 오류로 멈춘다.
사용: python3 tools/build_videos.py
"""
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "index.html"
DATA = ROOT / "data" / "videos.json"
START, END = "<!-- VIDEOS:START -->", "<!-- VIDEOS:END -->"
ARROW = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg>'

ROW = re.compile(
    r'<a class="row" href="(?P<href>[^"]+)".*?<img src="(?P<img>[^"]+)".*?'
    r'<span class="tag (?P<tag>use|rec)">.*?<span class="nm">(?P<nm>[^<]+)</span>.*?'
    r'<span class="pr">(?P<pr>[^<]+)</span>',
    re.S,
)


def main() -> int:
    page = PAGE.read_text(encoding="utf-8")
    data = json.loads(DATA.read_text(encoding="utf-8"))
    rows = {}
    for m in ROW.finditer(page):
        rows.setdefault(m["href"], m)

    cards = []
    for v in data["videos"]:
        vid = v["id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
            sys.exit(f"영상 ID 형식 오류: {vid}")
        items = []
        for href in v["products"]:
            r = rows.get(href)
            if r is None:
                sys.exit(f"카테고리 목록에 없는 링크: {href} ({v['title']})")
            if r["tag"] != "use":
                sys.exit(f"밤식이 실사용이 아닌 제품: {r['nm']} ({v['title']})")
            items.append(
                f'<a class="vit" href="{href}" target="_blank" rel="sponsored noopener">'
                f'<span class="thumb"><img src="{r["img"]}" alt="" loading="lazy" referrerpolicy="no-referrer" '
                f"onerror=\"this.parentNode.classList.add('nf')\"></span>"
                f'<span class="meta"><span class="nm">{r["nm"]}</span><span class="pr">{r["pr"]}</span></span>'
                f'<span class="buy">구매</span></a>'
            )
        t = html.escape(v["title"])
        cards.append(
            f'<article class="vcard"><a class="vtop" href="https://www.youtube.com/shorts/{vid}" target="_blank" rel="noopener">'
            f'<span class="vimg"><img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" loading="lazy"><span class="play">▶ 영상 보기</span></span>'
            f'<span class="vtt"><small>{html.escape(v["date"])} · {html.escape(v.get("note", ""))}</small><b>{t}</b></span></a>'
            f'<div class="vits">{"".join(items)}</div></article>'
        )

    section = (
        f'{START}<section class="start" id="videos"><h2>영상 속 밤식이 생활템</h2>'
        f'<p>최근 영상과 같은 상황에서 밤식이가 실제로 쓰는 것들이에요. ({html.escape(data["updated"])} 업데이트)</p>'
        f'<div class="vgrid">{"".join(cards)}</div></section>{END}'
    )
    if START in page:
        page = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _: section, page, flags=re.S)
    else:
        anchor = '<section class="start" id="popular">'
        if anchor not in page:
            sys.exit("삽입 위치(#popular)를 찾지 못함")
        page = page.replace(anchor, section + anchor, 1)
    PAGE.write_text(page, encoding="utf-8")
    print(f"영상 {len(cards)}개 반영")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
