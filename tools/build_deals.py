"""data/deals.json -> deals/<코드>/index.html (특가 카드) + deals/index.html (최근 특가 목록).

카톡 특가방 글에는 쿠팡 링크 대신 이 카드 주소를 건다.
(쿠팡 파트너스 운영정책 4.1: 메일·메신저·SMS로 클릭 요청 메시지 발송 금지,
 등록되지 않은 미디어 노출 금지, 광고 링크 조작 금지 → 자동 이동 없이 사람이 버튼을 누르게 한다.)

상품 이름·사진·실사용/추천 표시는 index.html 카테고리 목록의 같은 링크 행에서 가져온다.
목록에 없는 링크, 가격·확인일 없는 항목은 오류로 멈춘다.
사용: python3 tools/build_deals.py
"""
import html
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "index.html"
DATA = ROOT / "data" / "deals.json"
OUT = ROOT / "deals"
SITE = "https://hmz9wz7wj4-dot.github.io/bamsik"
NOTICE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."

ROW = re.compile(
    r'<a class="row" href="(?P<href>[^"]+)".*?<img src="(?P<img>[^"]+)".*?'
    r'<span class="tag (?P<tag>use|rec)">.*?<span class="nm">(?P<nm>[^<]+)</span>',
    re.S,
)

CSS = """:root{--ground:#efe5d6;--paper:#fbf7f1;--ink:#241812;--ink2:#6b5546;--line:#ddcfbd;--fur:#b5692f;--fur-d:#8c4b1c;--use:#2f5e43;--usebg:#dfe9df;--recbg:#ece1d2}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--ground);color:var(--ink);font-family:"Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;line-height:1.5;word-break:keep-all;-webkit-font-smoothing:antialiased;font-feature-settings:"tnum"}
a{color:inherit;text-decoration:none}img{display:block;max-width:100%}
.wrap{max-width:520px;margin:0 auto;padding:16px 16px 40px}
.notice{font-size:13px;line-height:1.5;color:var(--ink2);background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:10px 12px}
.notice b{color:var(--ink)}
.card{margin-top:14px;background:var(--paper);border:1px solid var(--line);border-radius:20px;overflow:hidden}
.card .pimg{background:#fff;aspect-ratio:1/1}.card .pimg img{width:100%;height:100%;object-fit:contain}
.card .bd{padding:18px}
.tag{display:inline-block;font-size:12px;font-weight:700;padding:3px 8px;border-radius:999px}
.tag.use{background:var(--usebg);color:var(--use)}.tag.rec{background:var(--recbg);color:var(--fur-d)}
h1{margin-top:8px;font-size:21px;line-height:1.35;letter-spacing:-.02em}
.price{margin-top:10px;font-size:30px;font-weight:800;letter-spacing:-.03em}
.price small{font-size:14px;font-weight:600;color:var(--ink2);margin-left:6px}
.usual{font-size:14px;color:var(--ink2)}.usual s{margin-right:4px}
.basis{margin-top:8px;font-size:14px;color:var(--ink2)}
.cm{margin-top:12px;font-size:15px}
.chk{margin-top:12px;font-size:13px;color:var(--ink2)}
.buy{margin-top:16px;display:flex;align-items:center;justify-content:center;height:54px;border-radius:14px;background:var(--fur);color:#fff;font-size:17px;font-weight:800}
.more{margin-top:18px;display:flex;gap:8px;flex-wrap:wrap}
.more a{flex:1;min-width:140px;text-align:center;padding:12px;border-radius:12px;background:var(--paper);border:1px solid var(--line);font-size:14px;font-weight:700}
.list{margin-top:14px;display:grid;gap:10px}
.li{display:flex;gap:12px;align-items:center;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:10px}
.li img{width:72px;height:72px;object-fit:contain;background:#fff;border-radius:10px;flex:none}
.li .nm{font-size:15px;font-weight:700;line-height:1.35}.li .pr{font-size:14px;color:var(--ink2)}
h2{margin-top:6px;font-size:22px;letter-spacing:-.02em}"""


def won(n: int) -> str:
    return f"{n:,}원"


def head(title: str, desc: str, img: str, url: str) -> str:
    e = html.escape
    return (
        '<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        f"<title>{e(title)}</title><meta name=\"description\" content=\"{e(desc)}\">"
        f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
        f'<meta property="og:image" content="{e(img)}"><meta property="og:url" content="{e(url)}">'
        '<meta name="theme-color" content="#efe5d6"><meta name="robots" content="noindex">'
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">'
        f"<style>{CSS}</style></head><body><main class=\"wrap\">"
        f'<p class="notice"><b>{NOTICE}</b></p>'
    )


# 특가 목록(deals/index.html)에만 쓰는 모양. 2026-12-25 대표 "바꿔" — 전후 그림: 05_디자인/unslop시험_특가목록_20261225
LIST_CSS = """.notice{background:none;border:0;padding:0}
.top{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;margin-top:12px}.top>div{padding-bottom:20px}
.top h1{margin:0;font-size:28px;line-height:1.25;font-weight:700}.top p{margin-top:8px;font-size:13px;line-height:1.55;color:var(--ink2)}
.top img{width:148px;height:158px;object-fit:cover;object-position:top;flex:none}
.list{margin-top:0;gap:0;background:var(--paper);border-radius:16px;overflow:hidden}
.li{border:0;border-radius:0;background:none;padding:16px;gap:16px;position:relative}
.li+.li::before{content:"";position:absolute;left:104px;right:16px;top:0;height:1px;background:var(--line)}
.li img{border-radius:8px}.li .nm{display:block;font-weight:500;line-height:1.45}
.li .pr{display:block;margin-top:4px;font-size:20px;font-weight:700;color:var(--ink);line-height:1.3}
.li .at{display:block;font-size:12px;color:var(--ink2)}
.li:active{background:var(--recbg)}a:focus-visible{outline:2px solid var(--fur-d);outline-offset:-2px}
.more a{border:0;font-weight:500}.more a:last-child{background:var(--fur-d);color:#fff;font-weight:700}"""


def list_page(items: list, room: str) -> str:
    """items: (code, img, nm, price, checked_at). img·nm·checked_at 은 이미 escape 된 글."""
    times = sorted({i[4] for i in items})
    days = sorted({t.split(" ")[0] for t in times})
    if len(times) == 1:
        when = f"가격은 {times[0]}에 확인했어요."
    elif len(days) == 1:
        when = f"가격은 {days[0]}에 확인했어요."
    else:
        when = "가격을 확인한 때는 상품마다 적었어요."
    lis = "".join(
        f'<a class="li" href="{c}/"><img src="{img}" alt="" loading="lazy" referrerpolicy="no-referrer">'
        f'<span><span class="nm">{nm}</span><span class="pr">{won(price)}</span>'
        + (f'<span class="at">{at} 확인</span>' if len(days) > 1 else "") + "</span></a>"
        for c, img, nm, price, at in items
    )
    return (
        head("밤식이네 특가", "진돗개 밤식이네가 고른 강아지·고양이 용품 특가", f"{SITE}/img/hero.jpg", f"{SITE}/deals/")
        .replace("</style>", LIST_CSS + "</style>", 1)
        + f'<header class="top"><div><h1>밤식이네 특가</h1><p>{when} 쿠팡에서 바뀔 수 있어요.</p></div>'
        '<img src="../img/hero_dog.webp" alt="밤식이"></header>'
        f'<div class="list">{lis}</div><nav class="more"><a href="{SITE}/">밤식이네 쇼핑 목록</a>'
        + (f'<a href="{html.escape(room)}" target="_blank" rel="noopener">특가 알림방</a>' if room else "")
        + "</nav></main></body></html>"
    )


def main() -> int:
    page = PAGE.read_text(encoding="utf-8")
    data = json.loads(DATA.read_text(encoding="utf-8"))
    rows = {}
    for m in ROW.finditer(page):
        rows.setdefault(m["href"], m)
    room = data.get("room_url", "").strip()
    if room and not room.startswith("https://open.kakao.com/"):
        sys.exit(f"room_url 은 오픈채팅 주소여야 함: {room}")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    e = html.escape
    items = []
    for d in data["deals"]:
        href = d["link"]
        code = href.rstrip("/").rsplit("/", 1)[-1]
        if not re.fullmatch(r"[A-Za-z0-9]{6,20}", code):
            sys.exit(f"링크 형식 오류: {href}")
        cat = d.get("category", "pet")
        if cat in ("life", "appliance"):
            # 반려용품이 아닌 특가(밤식이 엄마아빠 특가): 쇼핑 페이지 목록에는 넣지 않고 이름·사진을 직접 받는다.
            if not d.get("name") or not str(d.get("img", "")).startswith("https://"):
                sys.exit(f"생활·가전 특가는 name·img(https) 필요: {href}")
            if not href.startswith("https://link.coupang.com/a/"):
                sys.exit(f"쿠팡 파트너스 링크가 아님: {href}")
            r = {"href": href, "img": e(d["img"]), "tag": cat, "nm": e(d["name"])}
        elif cat != "pet":
            sys.exit(f"알 수 없는 category: {cat}")
        else:
            r = rows.get(href)
            if r is None and d.get("name") and str(d.get("img", "")).startswith("https://") and href.startswith("https://link.coupang.com/a/"):
                # 2026-12-24 대표 OK: 쇼핑 페이지 목록 밖의 반려용품 특가(가격 추적 근거로 고른 상품)는 이름·사진을 직접 받는다.
                r = {"href": href, "img": e(d["img"]), "tag": "rec", "nm": e(d["name"])}
        if r is None:
            sys.exit(f"카테고리 목록에 없는 링크: {href}")
        if not isinstance(d.get("price"), int) or not d.get("checked_at"):
            sys.exit(f"가격·확인일 누락: {r['nm']}")
        usual = d.get("usual")
        if usual is not None and not d.get("usual_basis"):
            sys.exit(f"평소가에는 근거(usual_basis) 필요: {r['nm']}")
        if r["tag"] == "use":
            tag = '<span class="tag use">밤식이 실사용</span>'
        elif r["tag"] == "rec":
            tag = '<span class="tag rec">특가</span>'
        else:
            tag = '<span class="tag rec">밤식이 엄마아빠 특가</span>'
        nm = r["nm"]  # index.html 에서 이미 escape 된 텍스트
        url = f"{SITE}/deals/{code}/"
        price = f'<p class="price">{won(d["price"])}<small>{e(d["checked_at"])} 확인</small></p>'
        if usual:
            price += f'<p class="usual"><s>{won(usual)}</s>{e(d["usual_basis"])}</p>'
        body = (
            f'<article class="card"><div class="pimg"><img src="{r["img"]}" alt="" referrerpolicy="no-referrer"></div>'
            f'<div class="bd">{tag}<h1>{nm}</h1>{price}'
            f'<p class="basis">{e(d.get("basis", ""))}</p>'
            + (f'<p class="cm">{e(d["comment"])}</p>' if d.get("comment") else "") +
            '<p class="chk">가격·재고·카드 할인은 수시로 바뀌어요. 결제 전에 쿠팡에서 꼭 확인해 주세요.</p>'
            f'<a class="buy" href="{href}" target="_blank" rel="sponsored noopener">쿠팡에서 보기</a></div></article>'
            '<nav class="more"><a href="../">다른 특가 보기</a>'
            f'<a href="{SITE}/">밤식이네 쇼핑 목록</a>'
            + (f'<a href="{e(room)}" target="_blank" rel="noopener">특가 알림방</a>' if room else "")
            + "</nav></main></body></html>"
        )
        desc = f"{won(d['price'])} ({d['checked_at']} 확인) · {d.get('basis', '')}"
        (OUT / code).mkdir()
        og = r["img"]
        try:  # 2026-12-25 대표 '이거 좋다': 링크 미리보기 자리에 가격 비교 그림
            sys.path.insert(0, str(pathlib.Path(__file__).parent))
            import og_image
            if og_image.make({**d, "name": html.unescape(nm), "img": html.unescape(r["img"])}, OUT / code / "og.png"):
                og = f"{url}og.png?v={re.sub(r'[^0-9]', '', d['checked_at'])}"
        except Exception as ex:  # noqa: BLE001
            print(f"가격 비교 그림 실패({code}): {ex}")
        (OUT / code / "index.html").write_text(head(f"{html.unescape(nm)} | 밤식이네 특가", desc, og, url) + body, encoding="utf-8")
        items.append((code, r["img"], nm, d["price"], e(d["checked_at"])))
    (OUT / "index.html").write_text(list_page(items, room), encoding="utf-8")
    print(f"특가 카드 {len(items)}개 생성 → deals/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
