#!/usr/bin/env python3
"""Tạo trang web "Linh tinh nhàu rũ trong lòng" từ các file trong thư mục bai/.

Mỗi bài là một file .md:

    ---
    tieu_de: Tên bài
    loai: tho            (tho | tan-van)
    ngay: 2026-12-20
    chu_de: Tình cũ     (chỉ dùng cho tản văn; thơ không hiện chủ đề)
    tap: Tên tập thơ    (chỉ cho thơ; bỏ trống = tập mặc định)
    thu_tu: 12          (tùy chọn: thứ tự trong tập)
    ghi_chu: Lấy cảm hứng từ…  (tùy chọn: dòng nhỏ cuối bài)
    tranh: ten-file.jpg  (trong thư mục tranh/, có thể để trống)
    loi_tua: Đôi dòng   (chỉ hiện ở tản văn, có thể để trống)
    trich: Câu trích    (tùy chọn, hiện trên thẻ khi bài không có tranh)

Ảnh bìa tập thơ: đặt vào thư mục tranh-tap/, tên file là tên tập viết không dấu,
nối bằng gạch ngang, vd: tranh-tap/goi-cho-ban.jpg
    ---

    Nội dung bài. Với thơ, dòng trống = ngắt khổ.

Chạy:  python3 build.py      → trang web nằm trong thư mục docs/
"""

import html
import re
import shutil
import unicodedata
from pathlib import Path

GOC = Path(__file__).resolve().parent
# đổi mỗi khi giao diện đổi, để trình duyệt (nhất là Safari) không dùng bản CSS cũ
import hashlib
PHIEN_BAN_CSS = hashlib.md5((GOC / "giao-dien" / "style.css").read_bytes()).hexdigest()[:8]
RA = GOC / "docs"

TEN_TRANG = "Linh tinh nhàu rũ trong lòng"
PHU_DE = "Mình là tân. và mình viết"
CHU_KY = "tân."
TAP_THO_MAC_DINH = "Bình yên mới khóc cho vừa bão giông"  # mọi bài thơ tự vào tập này
TEN_LOAI = {"tho": "Thơ", "tan-van": "Tản văn"}
TRANG_LOAI = {"tho": "tho.html", "tan-van": "tan-van.html"}

FONT = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?family=Dancing+Script:wght@500;600'
    '&family=Lora:ital,wght@0,400;0,600;1,400&subset=vietnamese&display=swap" rel="stylesheet">'
)


def e(s):
    return html.escape(s or "", quote=True)


def slug(s):
    s = s.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def ngay_viet(iso):
    if not iso:
        return ""
    y, m, d = iso.split("-")
    return f"{int(d)} tháng {int(m)}, {y}"


def doc_bai(f):
    raw = f.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if not m:
        raise SystemExit(f"Thiếu phần --- đầu bài trong {f.name}")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    bai = {
        "slug": f.stem,
        "tieu_de": meta.get("tieu_de", f.stem),
        "loai": meta.get("loai", "tho"),
        "ngay": meta.get("ngay", ""),
        "chu_de": meta.get("chu_de", ""),
        "tap": meta.get("tap", ""),
        "thu_tu": int(meta.get("thu_tu") or 0),
        "ghi_chu": meta.get("ghi_chu", ""),
        "tranh": meta.get("tranh", ""),
        "loi_tua": meta.get("loi_tua", ""),
        "trich": meta.get("trich", ""),
        "than": m.group(2).strip("\n"),
    }
    if bai["loai"] == "tho":
        bai["chu_de"] = ""  # thơ chỉ hiện ngày, không hiện chủ đề
        bai["tap"] = bai["tap"] or TAP_THO_MAC_DINH
    else:
        bai["tap"] = ""
    if bai["loai"] not in TEN_LOAI:
        raise SystemExit(f"{f.name}: loai phải là 'tho' hoặc 'tan-van'")
    return bai


def khung(tieu_de, noi_dung, goc="", dang_xem="", mo_ta=""):
    menu = [("index.html", "Bài viết mới nhất", ""), ("tho.html", "Thơ", "tho"), ("tan-van.html", "Tản văn", "tan-van")]
    li = "".join(
        f'<li><a href="{goc}{h}"{" class=\"dang-xem\"" if k == dang_xem else ""}>{t}</a></li>'
        for h, t, k in menu
    )
    tab = TEN_TRANG if tieu_de == TEN_TRANG else f"{tieu_de} · {TEN_TRANG}"
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(tab)}</title>
<meta name="description" content="{e(mo_ta or 'Thơ và tản văn của tân.')}">
<meta property="og:title" content="{e(tieu_de)}">
<meta property="og:description" content="{e(mo_ta)}">
{FONT}
<link rel="stylesheet" href="{goc}style.css?v={PHIEN_BAN_CSS}">
</head>
<body>
<header class="dau-trang">
  <p class="ten-trang"><a href="{goc}index.html">{e(TEN_TRANG)}</a></p>
  <p class="phu-de">{e(PHU_DE)}</p>
  <ul class="menu">{li}</ul>
</header>
{noi_dung}
<footer class="chan-trang">
  mọi bài viết thuộc về tác giả · vui lòng ghi nguồn khi chia sẻ
</footer>
</body>
</html>
"""


def mo_dau(bai):
    if bai["loai"] == "tho":
        dong = [l for l in bai["than"].splitlines() if l.strip()][:3]
        return "\n".join(dong) + "\n…"
    chu = bai["than"].split()
    return " ".join(chu[:32]) + ("…" if len(chu) > 32 else "")


def cau_trich(bai):
    if bai["trich"]:
        return bai["trich"]
    doan = bai["than"].strip().splitlines()[0]
    m = re.match(r"(.+?[.!?…])(\s|$)", doan)
    return m.group(1) if m else doan


def the(bai, goc=""):
    if bai["tranh"]:
        anh = (f'<div class="the-tranh"><img src="{goc}tranh/{e(bai["tranh"])}" '
               f'alt="Tranh minh họa cho {e(bai["tieu_de"])}" loading="lazy"></div>')
        mo = ""  # thơ đã nằm sẵn trong tranh, không cần trích thêm
    else:
        if bai["loai"] == "tho":
            dong = [l for l in bai["than"].splitlines() if l.strip()][:4]
            dong = "".join(f'<span>{e(l)}</span>' for l in dong)
            anh = f'<div class="the-chu the-chu-tho"><div>{dong}</div></div>'
        else:
            anh = f'<div class="the-chu">{e(cau_trich(bai))}</div>'
        mo = ""
    tt = ngay_viet(bai["ngay"])
    if bai["chu_de"]:
        tt += f" · {e(bai['chu_de'])}"
    tap = f'<div class="the-tap">Tập <em>{e(bai["tap"])}</em></div>' if bai["tap"] else ""
    return f"""<a class="the" href="{goc}bai/{bai['slug']}.html">
  {anh}
  <div class="the-noi-dung">
    <div class="the-loai">{TEN_LOAI[bai['loai']]}</div>
    <h2>{e(bai['tieu_de'])}</h2>
    {mo}
    {tap}
    <div class="thong-tin">{tt}</div>
  </div>
</a>"""


def trang_luoi(ds, tieu_de_muc="", goc="", dau="", cuoi=""):
    muc = (f'<h1 class="tieu-de-muc">{e(tieu_de_muc)}</h1>' if tieu_de_muc else "") + dau
    if not ds:
        return f'<main class="khung">{muc}<p class="trong">Chưa có bài nào ở đây.</p></main>'
    the_ds = "\n".join(the(b, goc) for b in ds)
    return f'<main class="khung">{muc}<div class="luoi">{the_ds}</div>{cuoi}</main>'


def than_tho(than):
    kho = re.split(r"\n\s*\n", than.strip("\n"))
    out = []
    for k in kho:
        dong = "".join(f'<span class="dong">{e(l.rstrip())}</span>' for l in k.splitlines())
        out.append(f'<p class="kho">{dong}</p>')
    return f'<div class="tho">{"".join(out)}</div>'


def than_tan_van(than):
    doan = [d.strip() for d in than.splitlines() if d.strip()]
    return '<div class="tan-van">' + "".join(f"<p>{e(d)}</p>" for d in doan) + "</div>"


def trang_bai(bai, truoc, sau):
    goc = "../"
    tt = ngay_viet(bai["ngay"])
    if bai["chu_de"]:
        tt += f' · <a href="{goc}chu-de/{slug(bai["chu_de"])}.html">{e(bai["chu_de"])}</a>'
    if bai["tap"]:
        tt = (f'Trong tập <a href="{goc}tap/{slug(bai["tap"])}.html"><em>{e(bai["tap"])}</em></a>'
              f'<br>{tt}')
    tranh = ""
    if bai["tranh"]:
        tranh = (f'<figure class="tranh-bai"><img src="{goc}tranh/{e(bai["tranh"])}" '
                 f'alt="Tranh minh họa cho {e(bai["tieu_de"])}"></figure>')
    loi_tua = f'<p class="loi-tua">{e(bai["loi_tua"])}</p>' if bai["loi_tua"] and bai["loai"] != "tho" else ""
    ghi_chu = f'<p class="ghi-chu">{e(bai["ghi_chu"])}</p>' if bai["ghi_chu"] else ""
    than = than_tho(bai["than"]) if bai["loai"] == "tho" else than_tan_van(bai["than"])
    nav = ""
    if truoc:
        nav += f'<a class="truoc" href="{truoc["slug"]}.html"><small>← Bài mới hơn</small>{e(truoc["tieu_de"])}</a>'
    if sau:
        nav += f'<a class="sau" href="{sau["slug"]}.html"><small>Bài cũ hơn →</small>{e(sau["tieu_de"])}</a>'
    noi_dung = f"""<article class="bai">
  <div class="bai-dau">
    <div class="the-loai">{TEN_LOAI[bai['loai']]}</div>
    <h1>{e(bai['tieu_de'])}</h1>
    <div class="thong-tin">{tt}</div>
  </div>
  {tranh}
  {loi_tua}
  {than}
  {ghi_chu}
  <p class="chu-ky">{e(CHU_KY)}</p>
  <nav class="chuyen-bai">{nav}</nav>
</article>"""
    return khung(bai["tieu_de"], noi_dung, goc, bai["loai"], mo_dau(bai).replace("\n", " / "))


def ghi(duong_dan, noi_dung):
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    duong_dan.write_text(noi_dung, encoding="utf-8")


def main():
    ds = [doc_bai(f) for f in sorted((GOC / "bai").glob("*.md"))]
    ds.sort(key=lambda b: (b["ngay"], b["slug"]), reverse=True)

    if RA.exists():
        shutil.rmtree(RA)
    RA.mkdir()
    shutil.copy(GOC / "giao-dien" / "style.css", RA / "style.css")
    shutil.copytree(GOC / "tranh", RA / "tranh")
    (GOC / "tranh-tap").mkdir(exist_ok=True)
    shutil.copytree(GOC / "tranh-tap", RA / "tranh-tap")
    (RA / ".nojekyll").touch()

    tap = {}
    for b in ds:
        if b["tap"]:
            tap.setdefault(b["tap"], []).append(b)
    # Trang Thơ: chỉ hiện các tập thơ (ảnh bìa + số bài); bấm vào mới thấy bài
    the_tap = []
    for t, n in tap.items():
        bia = next((f for f in sorted((GOC / "tranh-tap").glob(slug(t) + ".*"))
                    if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")), None)
        if bia:
            anh = f'<div class="the-tranh"><img src="tranh-tap/{bia.name}" alt="Bìa tập {e(t)}" loading="lazy"></div>'
        else:
            anh = f'<div class="bia-tam"><span>{e(t)}</span></div>'
        the_tap.append(f"""<a class="the the-tap-tho" href="tap/{slug(t)}.html">
  {anh}
  <div class="the-noi-dung">
    <div class="the-loai">Tập thơ</div>
    <h2>{e(t)}</h2>
    <div class="thong-tin">{len(n)} bài</div>
  </div>
</a>""")
    trang_tho = (f'<main class="khung"><h1 class="tieu-de-muc">Thơ</h1>'
                 f'<div class="luoi luoi-tap">{"".join(the_tap)}</div></main>') if the_tap else trang_luoi([], "Thơ")

    xem_them = '<p class="xem-them"><a href="tho.html">Xem các tập thơ →</a></p>'
    ghi(RA / "index.html", khung(TEN_TRANG, trang_luoi(ds[:3], "Mới viết", cuoi=xem_them)))
    ghi(RA / "tho.html", khung("Thơ", trang_tho, dang_xem="tho"))
    ghi(RA / "tan-van.html", khung("Tản văn", trang_luoi([b for b in ds if b["loai"] == "tan-van"], "Tản văn"),
                                   dang_xem="tan-van"))

    chu_de = {}
    for b in ds:
        if b["chu_de"]:
            chu_de.setdefault(b["chu_de"], []).append(b)
    for ten, nhom in chu_de.items():
        ghi(RA / "chu-de" / f"{slug(ten)}.html",
            khung(ten, trang_luoi(nhom, f"Chủ đề: {ten}", "../"), "../"))

    for ten, nhom in tap.items():
        nhom = sorted(nhom, key=lambda b: (b["thu_tu"] or 10**6, b["ngay"]))
        ghi(RA / "tap" / f"{slug(ten)}.html",
            khung(ten, trang_luoi(nhom, f"Tập thơ · {ten}", "../"), "../", "tho"))

    for i, b in enumerate(ds):
        truoc = ds[i - 1] if i > 0 else None
        sau = ds[i + 1] if i + 1 < len(ds) else None
        ghi(RA / "bai" / f"{b['slug']}.html", trang_bai(b, truoc, sau))

    print(f"Xong: {len(ds)} bài, {len(tap)} tập thơ, {len(chu_de)} chủ đề → {RA}")


if __name__ == "__main__":
    main()
