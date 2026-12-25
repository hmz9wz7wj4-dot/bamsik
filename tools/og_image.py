"""특가 카드 링크 미리보기 그림(1200x630) — 상품 사진 + 지금 가격·60일 최저·60일 평균 (2026-12-25 대표 '이거 좋다').
숫자는 deals.json 에 기록된 값만 쓴다. 평균(usual)이 없으면 그림을 만들지 않는다(None)."""
import io
import re
import urllib.request

from PIL import Image, ImageDraw, ImageFont

F = "C:/Windows/Fonts/"
INK, SUB, ACC, LOW, GRAY = "#2B2420", "#7A6C61", "#E0542E", "#E9A58E", "#CDBFB0"


def font(n: str, s: int):
    return ImageFont.truetype(F + n, s)


def fit(d, text, name, size, width):
    while size > 18 and d.textlength(text, font=font(name, size)) > width:
        size -= 2
    return font(name, size)


def make(deal: dict, out) -> bool:
    usual, price = deal.get("usual"), deal["price"]
    if not usual or usual <= price:
        return False
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), "#F6EFE4")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((50, 85, 450, 545), radius=28, fill="white")
    try:
        req = urllib.request.Request(deal["img"], headers={"User-Agent": "Mozilla/5.0"})
        ph = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=20).read())).convert("RGB")
        ph.thumbnail((360, 420))
        im.paste(ph, (250 - ph.width // 2, 315 - ph.height // 2))
    except Exception:  # noqa: BLE001
        return False
    X = 500
    d.text((X, 70), deal["name"], font=fit(d, deal["name"], "Pretendard-SemiBold.otf", 32, 660), fill=INK)
    d.text((X, 140), f"{price:,}원", font=font("Pretendard-SemiBold.otf", 104), fill=ACC)
    off = round((1 - price / usual) * 100)
    span = "60일 평균" if "60일" in deal.get("usual_basis", "") else "2주 평균"
    d.rounded_rectangle((X, 265, X + 400, 325), radius=30, fill=ACC)
    d.text((X + 200, 295), f"{span}보다 {off}% 낮음", font=font("Pretendard-SemiBold.otf", 30), fill="white", anchor="mm")
    rows = [("지금", price, ACC)]
    if deal.get("low60"):
        rows.append(("60일 최저", deal["low60"], LOW))
    rows.append((span, usual, GRAY))
    mx = max(v for _, v, _ in rows)
    bx0, bx1, y = X + 150, 1000, 360
    for lab, v, c in rows:
        d.text((X, y + 6), lab, font=font("Pretendard-Medium.otf", 28), fill=INK)
        e = bx0 + int((bx1 - bx0) * v / mx)
        d.rounded_rectangle((bx0, y, e, y + 42), radius=10, fill=c)
        d.text((e + 12, y + 5), f"{v:,}원", font=font("Pretendard-SemiBold.otf", 28), fill=INK)
        y += 62
    m = re.search(r"폴센트 (\d+/\d+)", deal.get("usual_basis", ""))
    src = f"60일 평균·최저 폴센트 {m.group(1)} 확인" if m else f"평균 {deal.get('usual_basis', '')}"
    foot = f"지금 가격 {deal['checked_at']} 쿠팡 확인 · {src}"
    d.text((X, 560), foot, font=fit(d, foot, "Pretendard-Regular.otf", 22, 660), fill=SUB)
    im.save(out, optimize=True)
    return True
