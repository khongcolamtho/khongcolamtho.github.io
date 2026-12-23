#!/usr/bin/env python3
"""Tạo trang web "Linh tinh nhàu rũ trong lòng".

Bài thơ nằm trong bai/tho/, truyện ngắn trong bai/truyen-ngan/. Mỗi bài là một file .md
(có thể sửa trực tiếp hoặc qua trang chỉnh sửa Pages CMS, cấu hình ở .pages.yml):

    ---
    tieu_de: Tên bài
    ngay: 2026-12-20
    tap: Tên tập thơ    (chỉ cho thơ; bỏ trống = tập mặc định)
    thu_tu: 12          (tùy chọn: thứ tự trong tập)
    chu_de: [Quê, Tết]  (chỉ cho truyện ngắn; một hoặc nhiều chủ đề)
    ghi_chu: Lấy cảm hứng từ…  (tùy chọn: dòng nhỏ cuối bài)
    tranh: /tranh/ten-file.jpg  (ảnh hoặc GIF, có thể để trống)
    video: /tranh/ten-file.mp4  (tùy chọn: video ngắn hiện thay tranh)
    loi_tua: Đôi dòng   (chỉ hiện ở truyện ngắn)
    trich: Câu trích    (truyện ngắn: hiện trên thẻ khi bài không có tranh)
    ---

    Nội dung bài. Với thơ, dòng trống = ngắt khổ.

Danh sách tập thơ (tên, ảnh bìa, thứ tự hiện) nằm trong tap-tho.yml.
Ảnh lớn được tự thu nhỏ khi build (cần Pillow; không có thì chép nguyên).

Chạy:  python3 build.py      → trang web nằm trong thư mục docs/
"""

import html
import json
import re
import shutil
import unicodedata
from pathlib import Path

GOC = Path(__file__).resolve().parent
# đổi mỗi khi giao diện đổi, để trình duyệt (nhất là Safari) không dùng bản CSS cũ
import hashlib
PHIEN_BAN_CSS = hashlib.md5((GOC / "giao-dien" / "style.css").read_bytes()).hexdigest()[:8]
PHIEN_BAN_JS = hashlib.md5((GOC / "giao-dien" / "tim-kiem.js").read_bytes()).hexdigest()[:8]
RA = GOC / "docs"

TEN_TRANG = "Linh tinh nhàu rũ trong lòng"
PHU_DE = "Mình là tân. và mình viết"
CHU_KY = "tân."
TAP_THO_MAC_DINH = "Bình yên mới khóc cho vừa bão giông"  # mọi bài thơ tự vào tập này
TEN_LOAI = {"tho": "Thơ", "truyen-ngan": "Truyện ngắn"}
TRANG_LOAI = {"tho": "tho.html", "truyen-ngan": "truyen-ngan.html"}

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
    if not iso or iso.count("-") != 2:
        return ""
    y, m, d = iso.split("-")
    return f"{int(d)} tháng {int(m)}, {y}"


def _vo_huong(v):
    """Một giá trị trên một dòng: bỏ ngoặc, hiểu số; rỗng/null → ''."""
    v = v.strip()
    if v[:1] in ("'", '"') and v[-1:] != v[:1]:
        v = re.sub(r"\s+#.*$", "", v)
    if v in ("", "~", "null", "Null", "NULL"):
        return ""
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return json.loads(v)
    if v.startswith("[") and v.endswith("]"):
        phan = re.findall(r"'(?:[^']|'')*'|\"(?:[^\"\\\\]|\\\\.)*\"|[^,]+", v[1:-1])
        return [_vo_huong(x) for x in phan if x.strip()]
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    return re.sub(r"\s+#.*$", "", v)


def _thut(l):
    return len(l) - len(l.lstrip(" "))


def _yaml_nho(text):
    """Đọc phần YAML đơn giản trang này dùng, khi máy không có PyYAML:
    khóa: giá trị, chuỗi có ngoặc, khối | và >, danh sách '- …',
    và danh sách các mục nhiều khóa (như tap-tho.yml)."""
    L = [l.rstrip() for l in text.replace("\t", "  ").splitlines()]
    L = [l if not l.lstrip().startswith("#") else "" for l in L]
    n = len(L)

    def bo_trong(i):
        while i < n and not L[i].strip():
            i += 1
        return i

    def khoi_chu(i, cha, kieu):
        # khối | hoặc >: lấy mọi dòng thụt sâu hơn khóa cha (kể cả dòng trống)
        dong, j = [], i
        while j < n and (not L[j].strip() or _thut(L[j]) > cha):
            dong.append(L[j]); j += 1
        while dong and not dong[-1].strip():
            dong.pop()
        lui = min((_thut(x) for x in dong if x.strip()), default=0)
        dong = [x[lui:] for x in dong]
        if kieu.startswith(">"):
            gt, doan = [], []
            for x in dong:
                if x.strip():
                    doan.append(x)
                else:
                    gt.append(" ".join(doan)); doan = []
            gt.append(" ".join(doan))
            chu = "\n".join(gt)
        else:
            chu = "\n".join(dong)
        return (chu if kieu.endswith("-") else chu + "\n"), j

    def ban_do(i, thut):
        kq = {}
        i = bo_trong(i)
        while i < n and _thut(L[i]) == thut and not L[i].lstrip().startswith("- "):
            k, _, v = L[i].strip().partition(":")
            k, v = k.strip().strip("'\""), v.strip()
            i += 1
            if v[:1] in ("|", ">"):
                kq[k], i = khoi_chu(i, thut, v)
            elif v == "":
                j = bo_trong(i)
                if j < n and L[j].lstrip().startswith("- ") and _thut(L[j]) >= thut:
                    kq[k], i = danh_sach(j, _thut(L[j]))
                else:
                    kq[k] = ""
            else:
                kq[k] = _vo_huong(v)
            i = bo_trong(i)
        return kq, i

    def danh_sach(i, thut):
        ds = []
        while i < n and _thut(L[i]) == thut and L[i].lstrip().startswith("- "):
            sau = L[i].lstrip()[2:]
            if re.match(r"[^'\"\[][^:]*:(\s|$)", sau):
                # mục nhiều khóa: coi phần sau '- ' như dòng đầu của một bản đồ
                L[i] = " " * (thut + 2) + sau
                muc, i = ban_do(i, thut + 2)
                ds.append(muc)
            else:
                ds.append(_vo_huong(sau)); i += 1
            i = bo_trong(i)
        return ds, i

    i = bo_trong(0)
    if i < n and L[i].lstrip().startswith("- "):
        return danh_sach(i, _thut(L[i]))[0]
    return ban_do(i, _thut(L[i]) if i < n else 0)[0]


try:
    import yaml as _pyyaml

    def doc_yaml(text):
        return _pyyaml.safe_load(text) or {}
except ImportError:
    doc_yaml = _yaml_nho


def chuoi(v):
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return ", ".join(chuoi(x) for x in v)
    return str(v).strip()


def ten_anh(v):
    """'/tranh/a.jpg', 'tranh/a.jpg' hay 'a.jpg' → 'a.jpg'."""
    return chuoi(v).rsplit("/", 1)[-1]


def doc_bai(f):
    raw = f.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n?---\n?(.*)", raw, re.S)
    if not m:
        raise SystemExit(f"Thiếu phần --- đầu bài trong {f.name}")
    meta = doc_yaml(m.group(1)) or {}
    loai = f.parent.name if f.parent.name in TEN_LOAI else chuoi(meta.get("loai")) or "tho"
    if "tan-van" in (f.parent.name, loai):
        loai = "truyen-ngan"  # tên cũ của mục Truyện ngắn
    cd = meta.get("chu_de") or []
    if isinstance(cd, str):
        cd = [x for x in (y.strip() for y in cd.split(",")) if x]
    bai = {
        "slug": slug(f.stem) or f.stem,  # tên file tự đặt có thể còn chữ "đ"
        "tieu_de": chuoi(meta.get("tieu_de")) or f.stem,
        "loai": loai,
        "ngay": chuoi(meta.get("ngay"))[:10],
        "chu_de": [chuoi(x) for x in cd if chuoi(x)],
        "tap": chuoi(meta.get("tap")),
        "thu_tu": int(meta.get("thu_tu") or 0),
        "ghi_chu": chuoi(meta.get("ghi_chu")),
        "tranh": ten_anh(meta.get("tranh")),
        "video": ten_anh(meta.get("video")),
        "loi_tua": chuoi(meta.get("loi_tua")),
        "trich": chuoi(meta.get("trich")),
        "than": m.group(2).strip("\n"),
    }
    if bai["loai"] not in TEN_LOAI:
        raise SystemExit(f"{f.name}: loai phải là 'tho' hoặc 'truyen-ngan'")
    if bai["loai"] == "tho":
        bai["chu_de"] = []  # thơ chỉ hiện ngày, không hiện chủ đề
        bai["tap"] = bai["tap"] or TAP_THO_MAC_DINH
    else:
        bai["tap"] = ""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", bai["ngay"]):
        bai["ngay"] = ""
    return bai


def khung(tieu_de, noi_dung, goc="", dang_xem="", mo_ta=""):
    menu = [("index.html", "Bài viết mới nhất", ""), ("tho.html", "Thơ", "tho"), ("truyen-ngan.html", "Truyện ngắn", "truyen-ngan")]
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
<meta name="description" content="{e(mo_ta or 'Thơ và truyện ngắn của tân.')}">
<meta property="og:title" content="{e(tieu_de)}">
<meta property="og:description" content="{e(mo_ta)}">
{FONT}
<link rel="stylesheet" href="{goc}style.css?v={PHIEN_BAN_CSS}">
</head>
<body>
<header class="dau-trang">
  <div class="tim" role="search" data-goc="{goc}">
    <button class="tim-nut" type="button" aria-label="Tìm kiếm" aria-expanded="false"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M15.5 15.5 21 21" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></button>
    <input class="tim-o" type="search" placeholder="Tìm bài…" aria-label="Tìm bài theo tên hoặc câu chữ" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="tim-kq">
    <ul class="tim-kq" id="tim-kq" hidden></ul>
  </div>
  <p class="ten-trang"><a href="{goc}index.html">{e(TEN_TRANG)}</a></p>
  <p class="phu-de">{e(PHU_DE)}</p>
  <ul class="menu">{li}</ul>
</header>
{noi_dung}
<footer class="chan-trang">
  mọi bài viết thuộc về tác giả · vui lòng ghi nguồn khi chia sẻ
</footer>
<script src="{goc}tim-kiem.js?v={PHIEN_BAN_JS}" defer></script>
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


VIDEO = (".mp4", ".webm", ".mov", ".m4v")


def hinh(thu_muc, anh, video, mo_ta, goc="", day_du=False):
    """Thẻ <img> cho ảnh/GIF, hoặc <video> tự chạy, không tiếng, lặp lại như GIF.
    day_du=True (trang bài): video có thêm nút điều khiển để bật tiếng."""
    if video and video.lower().endswith(VIDEO):
        cho = f' poster="{goc}{thu_muc}/{e(anh)}"' if anh else ""
        nut = " controls" if day_du else ""
        return (f'<video src="{goc}{thu_muc}/{e(video)}"{cho} autoplay muted loop playsinline '
                f'preload="metadata"{nut} aria-label="{e(mo_ta)}"></video>')
    lazy = "" if day_du else ' loading="lazy"'
    return f'<img src="{goc}{thu_muc}/{e(anh)}" alt="{e(mo_ta)}"{lazy}>'


def the(bai, goc="", kem_loi_tua=False):
    if bai["tranh"] or bai["video"]:
        anh = ('<div class="the-tranh">'
               + hinh("tranh", bai["tranh"], bai["video"], f"Tranh minh họa cho {bai['tieu_de']}", goc)
               + "</div>")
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
        tt += " · " + ", ".join(e(c) for c in bai["chu_de"])
    tap = f'<div class="the-tap">Tập <em>{e(bai["tap"])}</em></div>' if bai["tap"] else ""
    # trang chủ: thẻ truyện ngắn (khung tranh thấp hơn thẻ thơ) có lời tựa dưới ngày cho đỡ trống
    tua = ""
    if kem_loi_tua and bai["loai"] == "truyen-ngan" and bai["loi_tua"]:
        tua = f'\n    <p class="the-loi-tua">{e(bai["loi_tua"])}</p>'
    return f"""<a class="the the-{bai['loai']}" href="{goc}bai/{bai['slug']}.html">
  {anh}
  <div class="the-noi-dung">
    <div class="the-loai">{TEN_LOAI[bai['loai']]}</div>
    <h2>{e(bai['tieu_de'])}</h2>
    {mo}
    {tap}
    <div class="thong-tin">{tt}</div>{tua}
  </div>
</a>"""


def trang_luoi(ds, tieu_de_muc="", goc="", dau="", cuoi="", kem_loi_tua=False):
    muc = (f'<h1 class="tieu-de-muc">{e(tieu_de_muc)}</h1>' if tieu_de_muc else "") + dau
    if not ds:
        return f'<main class="khung">{muc}<p class="trong">Chưa có bài nào ở đây.</p></main>'
    the_ds = "\n".join(the(b, goc, kem_loi_tua) for b in ds)
    return f'<main class="khung">{muc}<div class="luoi">{the_ds}</div>{cuoi}</main>'


def than_tho(than):
    kho = re.split(r"\n\s*\n", than.strip("\n"))
    out = []
    for k in kho:
        dong = "".join(f'<span class="dong">{e(l.rstrip())}</span>' for l in k.splitlines())
        out.append(f'<p class="kho">{dong}</p>')
    return f'<div class="tho">{"".join(out)}</div>'


def than_truyen_ngan(than):
    doan = [d.strip() for d in than.splitlines() if d.strip()]
    return '<div class="truyen-ngan">' + "".join(f"<p>{e(d)}</p>" for d in doan) + "</div>"


def trang_bai(bai, truoc, sau):
    goc = "../"
    tt = ngay_viet(bai["ngay"])
    if bai["chu_de"]:
        tt += " · " + ", ".join(f'<a href="{goc}chu-de/{slug(c)}.html">{e(c)}</a>' for c in bai["chu_de"])
    if bai["tap"]:
        tt = (f'Trong tập <a href="{goc}tap/{slug(bai["tap"])}.html"><em>{e(bai["tap"])}</em></a>'
              f'<br>{tt}')
    tranh = ""
    if bai["tranh"] or bai["video"]:
        tranh = ('<figure class="tranh-bai">'
                 + hinh("tranh", bai["tranh"], bai["video"], f"Tranh minh họa cho {bai['tieu_de']}", goc, True)
                 + "</figure>")
    loi_tua = f'<p class="loi-tua">{e(bai["loi_tua"])}</p>' if bai["loi_tua"] and bai["loai"] != "tho" else ""
    ghi_chu = f'<p class="ghi-chu">{e(bai["ghi_chu"])}</p>' if bai["ghi_chu"] else ""
    than = than_tho(bai["than"]) if bai["loai"] == "tho" else than_truyen_ngan(bai["than"])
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


ANH = (".jpg", ".jpeg", ".png", ".webp")
CANH_DAI_NHAT = 1400  # ảnh dài hơn số điểm ảnh này sẽ được thu nhỏ trên trang


def chep_anh(nguon, dich):
    """Chép thư mục ảnh sang docs/, thu nhỏ ảnh quá lớn (ảnh gốc giữ nguyên)."""
    dich.mkdir(parents=True, exist_ok=True)
    if not nguon.exists():
        return
    try:
        from PIL import Image, ImageOps
    except ImportError:
        Image = None
    for f in sorted(nguon.iterdir()):
        if f.name.startswith(".") or not f.is_file():
            continue
        ra = dich / f.name
        if Image and f.suffix.lower() in ANH and f.stat().st_size > 400_000:
            try:
                with Image.open(f) as im:
                    if max(im.size) > CANH_DAI_NHAT:
                        im = ImageOps.exif_transpose(im)
                        im.thumbnail((CANH_DAI_NHAT, CANH_DAI_NHAT), Image.LANCZOS)
                        if f.suffix.lower() in (".jpg", ".jpeg"):
                            im.convert("RGB").save(ra, quality=85, optimize=True, progressive=True)
                        else:
                            im.save(ra, optimize=True)
                        continue
            except Exception as loi:
                print(f"  (không thu nhỏ được {f.name}: {loi})")
        shutil.copy(f, ra)


def doc_ds_tap():
    """tap-tho.yml: danh sách tập theo thứ tự hiện trên trang Thơ, kèm ảnh bìa."""
    f = GOC / "tap-tho.yml"
    if not f.exists():
        return []
    ds = doc_yaml(f.read_text(encoding="utf-8")) or []
    return [{"ten": chuoi(t.get("ten")), "bia": ten_anh(t.get("bia")), "video": ten_anh(t.get("video"))}
            for t in ds if isinstance(t, dict) and chuoi(t.get("ten"))]


def main():
    ds = [doc_bai(f) for f in sorted((GOC / "bai").rglob("*.md"))]
    # hai bài trùng địa chỉ (vd: thơ và truyện ngắn cùng tên): bài cũ giữ nguyên, bài mới thêm số
    da_dung = {b["slug"] for b in ds}
    da_gap = set()
    for b in sorted(ds, key=lambda b: b["ngay"]):
        if b["slug"] in da_gap:
            n = 2
            while f"{b['slug']}-{n}" in da_dung:
                n += 1
            b["slug"] = f"{b['slug']}-{n}"
            da_dung.add(b["slug"])
        da_gap.add(b["slug"])
    ds.sort(key=lambda b: (b["ngay"], b["slug"]), reverse=True)

    if RA.exists():
        shutil.rmtree(RA)
    RA.mkdir()
    shutil.copy(GOC / "giao-dien" / "style.css", RA / "style.css")
    shutil.copy(GOC / "giao-dien" / "tim-kiem.js", RA / "tim-kiem.js")
    chep_anh(GOC / "tranh", RA / "tranh")
    chep_anh(GOC / "tranh-tap", RA / "tranh-tap")
    (RA / ".nojekyll").touch()

    ds_tap = doc_ds_tap()
    tap = {t["ten"]: [] for t in ds_tap}  # thứ tự theo tap-tho.yml
    for b in ds:
        if b["tap"]:
            tap.setdefault(b["tap"], []).append(b)
    tap = {t: n for t, n in tap.items() if n}  # tập chưa có bài thì chưa hiện
    bia_tap = {t["ten"]: t["bia"] for t in ds_tap if t["bia"]}
    video_tap = {t["ten"]: t["video"] for t in ds_tap if t["video"]}
    # Trang Thơ: chỉ hiện các tập thơ (ảnh bìa + số bài); bấm vào mới thấy bài
    the_tap = []
    for t, n in tap.items():
        bia = bia_tap.get(t)
        if not (bia and (GOC / "tranh-tap" / bia).exists()):
            bia = next((f.name for f in sorted((GOC / "tranh-tap").glob(slug(t) + ".*"))
                        if f.suffix.lower() in ANH), None)
        vid = video_tap.get(t, "")
        if not (GOC / "tranh-tap" / vid).is_file():
            vid = ""
        if bia or vid:
            anh = f'<div class="the-tranh">{hinh("tranh-tap", bia or "", vid, f"Bìa tập {t}")}</div>'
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
    ghi(RA / "index.html", khung(TEN_TRANG, trang_luoi(ds[:3], "Mới viết", cuoi=xem_them, kem_loi_tua=True)))
    ghi(RA / "tho.html", khung("Thơ", trang_tho, dang_xem="tho"))
    ghi(RA / "truyen-ngan.html", khung("Truyện ngắn", trang_luoi([b for b in ds if b["loai"] == "truyen-ngan"], "Truyện ngắn"),
                                   dang_xem="truyen-ngan"))
    # địa chỉ cũ của mục này: chuyển sang trang mới để đường dẫn đã chia sẻ vẫn mở được
    ghi(RA / "tan-van.html", '<!DOCTYPE html>\n<html lang="vi"><head><meta charset="utf-8"><title>Truyện ngắn</title>'
        '<meta http-equiv="refresh" content="0; url=truyen-ngan.html">'
        '<link rel="canonical" href="truyen-ngan.html"></head>'
        '<body><a href="truyen-ngan.html">Truyện ngắn</a></body></html>\n')

    chu_de = {}
    for b in ds:
        for c in b["chu_de"]:
            chu_de.setdefault(c, []).append(b)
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

    # chỉ mục cho ô tìm kiếm
    chi_muc = []
    for b in ds:
        if b["loai"] == "tho":
            noi = " / ".join(l.strip() for l in b["than"].splitlines() if l.strip())
        else:
            noi = " ".join(l.strip() for l in b["than"].splitlines() if l.strip())
        chi_muc.append({
            "t": b["tieu_de"], "u": f"bai/{b['slug']}.html", "l": TEN_LOAI[b["loai"]],
            "p": b["tap"] or ", ".join(b["chu_de"]), "n": b["ngay"], "b": noi,
        })
    chi_muc = json.loads(unicodedata.normalize("NFC", json.dumps(chi_muc, ensure_ascii=False)))
    ghi(RA / "tim-kiem.json", json.dumps(chi_muc, ensure_ascii=False, separators=(",", ":")))

    print(f"Xong: {len(ds)} bài, {len(tap)} tập thơ, {len(chu_de)} chủ đề → {RA}")


if __name__ == "__main__":
    main()
