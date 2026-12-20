// Ô tìm kiếm ở đầu trang: tìm theo tên bài, tên tập, chủ đề và nội dung.
// Gõ có dấu hay không dấu đều được ("binh yen" tìm ra "bình yên").
(function () {
  var hop = document.querySelector(".tim");
  if (!hop) return;
  var goc = hop.getAttribute("data-goc") || "";
  var nut = hop.querySelector(".tim-nut");
  var o = hop.querySelector(".tim-o");
  var kq = hop.querySelector(".tim-kq");
  var ds = null, dangTai = null, chon = -1;

  // bỏ dấu từng chữ một, để vị trí chữ trong bản không dấu khớp với bản gốc
  function boDau(s) {
    var r = "";
    for (var i = 0; i < s.length; i++) {
      var c = s[i];
      if (c === "đ" || c === "Đ") { r += "d"; continue; }
      var b = c.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
      r += b.length === 1 ? b : c.toLowerCase().charAt(0) || " ";
    }
    return r;
  }

  function tai() {
    if (ds) return Promise.resolve(ds);
    if (!dangTai) {
      dangTai = fetch(goc + "tim-kiem.json")
        .then(function (r) { return r.json(); })
        .then(function (j) {
          ds = j.map(function (b) {
            b.nt = boDau(b.t);
            b.nphu = boDau(b.p || "");
            b.nb = boDau(b.b);
            b.lt = b.t.toLowerCase();
            b.lphu = (b.p || "").toLowerCase();
            b.lb = b.b.toLowerCase();
            return b;
          });
          return ds;
        })
        .catch(function () { dangTai = null; return []; });
    }
    return dangTai;
  }

  // tìm từ w ở đầu một chữ (để "yen" không khớp vào giữa "chuyen")
  function viTri(ban, w, tu) {
    var i = ban.indexOf(w, tu || 0);
    while (i > 0 && /[\p{L}\p{N}]/u.test(ban[i - 1])) i = ban.indexOf(w, i + 1);
    return i;
  }
  function co(ban, w) { return viTri(ban, w) !== -1; }

  // từ gõ có dấu thì tìm đúng dấu; không dấu thì tìm mọi kiểu dấu
  function tachTu(q) {
    return q.normalize("NFC").toLowerCase().split(/\s+/).filter(Boolean).map(function (w) {
      var k = boDau(w);
      return { w: k === w ? k : w, d: k !== w };
    });
  }
  function ban(b, phan, t) { return b[(t.d ? "l" : "n") + phan]; }
  function coTu(b, phan, t) { return co(ban(b, phan, t), t.w); }

  function thoat(s) {
    return s.replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  // tô đậm các từ tìm thấy trong chuỗi gốc
  function to(goc, nban, lban, tu) {
    var dau = [];
    tu.forEach(function (t) {
      var bn = t.d ? lban : nban, w = t.w;
      var i = viTri(bn, w);
      while (i !== -1) { dau.push([i, i + w.length]); i = viTri(bn, w, i + w.length); }
    });
    if (!dau.length) return thoat(goc);
    dau.sort(function (a, b) { return a[0] - b[0]; });
    var r = "", den = 0;
    dau.forEach(function (d) {
      if (d[0] < den) return;
      r += thoat(goc.slice(den, d[0])) + "<mark>" + thoat(goc.slice(d[0], d[1])) + "</mark>";
      den = d[1];
    });
    return r + thoat(goc.slice(den));
  }

  function trich(b, tu) {
    var i = -1;
    for (var k = 0; k < tu.length && i === -1; k++) i = viTri(ban(b, "b", tu[k]), tu[k].w);
    if (i === -1) return "";
    var a = Math.max(0, i - 40), z = Math.min(b.b.length, i + 90);
    while (a > 0 && b.b[a - 1] !== " ") a--;
    while (z < b.b.length && b.b[z] !== " ") z++;
    return (a > 0 ? "…" : "") + to(b.b.slice(a, z), b.nb.slice(a, z), b.lb.slice(a, z), tu) + (z < b.b.length ? "…" : "");
  }

  function tim(q) {
    var tu = tachTu(q);
    if (!tu.length) return [];
    var cum = { w: tu.map(function (t) { return t.w; }).join(" "), d: tu.some(function (t) { return t.d; }) };
    if (cum.d) cum.w = q.normalize("NFC").toLowerCase().trim().split(/\s+/).join(" ");
    var ra = [];
    ds.forEach(function (b) {
      for (var k = 0; k < tu.length; k++)
        if (!coTu(b, "t", tu[k]) && !coTu(b, "phu", tu[k]) && !coTu(b, "b", tu[k])) return;
      var diem = 0;
      if (coTu(b, "t", cum)) diem += 100;
      tu.forEach(function (t) { if (coTu(b, "t", t)) diem += 10; });
      if (coTu(b, "phu", cum)) diem += 5;
      if (coTu(b, "b", cum)) diem += 3;
      ra.push({ b: b, diem: diem, tu: tu });
    });
    ra.sort(function (x, y) { return y.diem - x.diem || (y.b.n > x.b.n ? 1 : -1); });
    return ra;
  }

  function hien(q) {
    if (!q.trim()) { dong(); return; }
    tai().then(function () {
      if (o.value !== q) return;
      var ra = tim(q);
      chon = -1;
      if (!ra.length) {
        kq.innerHTML = '<li class="tim-trong">Không tìm thấy bài nào.</li>';
      } else {
        kq.innerHTML = ra.slice(0, 30).map(function (r) {
          var b = r.b, tt = r.tu;
          var phu = b.l + (b.p ? " · " + to(b.p, b.nphu, b.lphu, tt) : "");
          var doan = tt.every(function (t) { return coTu(b, "t", t); })
            ? "" : trich(b, tt);
          return '<li><a href="' + goc + b.u + '">' +
            '<span class="tim-ten">' + to(b.t, b.nt, b.lt, tt) + "</span>" +
            '<span class="tim-phu">' + phu + "</span>" +
            (doan ? '<span class="tim-doan">' + doan + "</span>" : "") +
            "</a></li>";
        }).join("") + (ra.length > 30 ? '<li class="tim-trong">…và ' + (ra.length - 30) + " bài nữa, gõ thêm chữ để thu hẹp.</li>" : "");
      }
      kq.hidden = false;
      o.setAttribute("aria-expanded", "true");
    });
  }

  function dong() {
    kq.hidden = true;
    kq.innerHTML = "";
    chon = -1;
    o.setAttribute("aria-expanded", "false");
  }

  function danhDau(i) {
    var li = kq.querySelectorAll("a");
    if (!li.length) return;
    chon = (i + li.length) % li.length;
    li.forEach(function (a, k) { a.classList.toggle("dang-chon", k === chon); });
    li[chon].scrollIntoView({ block: "nearest" });
  }

  o.addEventListener("focus", function () { tai(); if (o.value.trim()) hien(o.value); });
  o.addEventListener("input", function () { hien(o.value); });
  o.addEventListener("keydown", function (ev) {
    if (ev.key === "ArrowDown") { ev.preventDefault(); danhDau(chon + 1); }
    else if (ev.key === "ArrowUp") { ev.preventDefault(); danhDau(chon - 1); }
    else if (ev.key === "Enter") {
      var a = kq.querySelectorAll("a")[chon < 0 ? 0 : chon];
      if (a) { ev.preventDefault(); location.href = a.href; }
    } else if (ev.key === "Escape") {
      if (o.value) { o.value = ""; dong(); } else { hop.classList.remove("mo"); o.blur(); }
    }
  });

  // điện thoại: bấm kính lúp để mở ô tìm
  nut.addEventListener("click", function () {
    var mo = hop.classList.toggle("mo");
    nut.setAttribute("aria-expanded", mo ? "true" : "false");
    if (mo) o.focus(); else dong();
  });

  document.addEventListener("click", function (ev) {
    if (!hop.contains(ev.target)) { dong(); if (!o.value) hop.classList.remove("mo"); }
  });
})();
