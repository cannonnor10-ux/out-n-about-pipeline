/* Hike list: search, town, difficulty, length, sourced-only tags, near me. Index loads after first paint. */
(function () {
  "use strict";
  var $ = function (s) { return document.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  var ALL = null, shown = 30, st = { q: "", town: "", d: {}, l: "", dog: false, season: false, paved: false, near: null };
  function hav(a, b, c, d) { var r = Math.PI / 180, x = Math.sin((c - a) * r / 2), y = Math.sin((d - b) * r / 2); return 7917.6 * Math.asin(Math.sqrt(x * x + Math.cos(a * r) * Math.cos(c * r) * y * y)); }
  function match(h) {
    if (st.q && (h.n + " " + h.p + " " + h.t).toLowerCase().indexOf(st.q) < 0) return false;
    if (st.town && h.t !== st.town) return false;
    var ds = Object.keys(st.d).filter(function (k) { return st.d[k]; });
    if (ds.length && ds.indexOf(h.d) < 0) return false;
    if (st.l) { var r = st.l.split("-"); if (h.m < +r[0] || h.m >= +r[1]) return false; }
    if (st.dog && h.dog !== true) return false;
    if (st.season && !(h.se && h.se.length)) return false;
    if (st.paved && (h.tg || []).indexOf("paved") < 0) return false;
    return true;
  }
  function row(h) {
    var heart = '<button class="heart" data-save="' + esc(JSON.stringify(h.sv)) + '" aria-label="Save ' + esc(h.n) + '" aria-pressed="false"><svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.4-9.4A5.2 5.2 0 0 1 12 6.3a5.2 5.2 0 0 1 9.4 4.8c-1.9 4.8-9.4 9.4-9.4 9.4z"/></svg></button>';
    var dist = st.near ? " · " + hav(st.near[0], st.near[1], h.lat, h.lon).toFixed(0) + " mi away" : "";
    return '<a class="hk" href="' + h.u + '"><div class="hkmap"><img src="' + h.u + 'thumb.svg" alt="" width="120" height="90" loading="lazy"></div><div class="evb"><h3>' + esc(h.n) + '</h3><div class="small muted">' + (h.p ? esc(h.p) + " · " : "Near ") + esc(h.t) + dist +
      '</div><div class="small hkstats"><b>' + h.m + " mi</b>" + (h.mk === "estimated" ? "<i>est.</i>" : "") + " · " + (h.c != null ? h.c.toLocaleString() + " ft" : "-") + " climb · " + esc(h.d) + "</div></div>" + heart + "</a>";
  }
  function apply() {
    if (!ALL) return;
    var list = ALL.filter(match);
    if (st.near) list.sort(function (a, b) { return hav(st.near[0], st.near[1], a.lat, a.lon) - hav(st.near[0], st.near[1], b.lat, b.lon); });
    else list.sort(function (a, b) { return b.q - a.q || (a.n < b.n ? -1 : 1); });
    $("#hlist").innerHTML = list.slice(0, shown).map(row).join("");
    $("#hcount").textContent = list.length + (list.length === 1 ? " hike" : " hikes");
    $("#hsort").textContent = st.near ? "Nearest first" : "Best data first";
    $("#hmore").hidden = list.length <= shown;
    $("#hnone").hidden = list.length > 0;
    if (window.ONA) window.ONA.paint();
  }
  function press(b, on) { b.classList.toggle("on", on); b.setAttribute("aria-pressed", on ? "true" : "false"); }
  $$("[data-hd]").forEach(function (b) { b.addEventListener("click", function () { st.d[b.dataset.hd] = !st.d[b.dataset.hd]; press(b, st.d[b.dataset.hd]); shown = 30; apply(); }); });
  $$("[data-hl]").forEach(function (b) { b.addEventListener("click", function () { st.l = st.l === b.dataset.hl ? "" : b.dataset.hl; $$("[data-hl]").forEach(function (x) { press(x, x.dataset.hl === st.l); }); shown = 30; apply(); }); });
  $$("[data-hf]").forEach(function (b) {
    b.addEventListener("click", function () {
      var k = b.dataset.hf;
      if (k === "near") {
        if (st.near) { st.near = null; press(b, false); apply(); return; }
        if (!navigator.geolocation) return;
        navigator.geolocation.getCurrentPosition(function (p) { st.near = [p.coords.latitude, p.coords.longitude]; press(b, true); apply(); },
          function () { var t = $("#toast"); if (t) { t.textContent = "Location is off"; t.classList.add("show"); setTimeout(function () { t.classList.remove("show"); }, 2200); } });
        return;
      }
      st[k] = !st[k]; press(b, st[k]); shown = 30; apply();
    });
  });
  var tm; $("#hq").addEventListener("input", function (e) { clearTimeout(tm); tm = setTimeout(function () { st.q = e.target.value.trim().toLowerCase(); shown = 30; apply(); }, 150); });
  $("#htown").addEventListener("change", function (e) { st.town = e.target.value; shown = 30; apply(); });
  $("#hmore").addEventListener("click", function () { shown += 40; apply(); });
  fetch("/assets/hikes-index.json").then(function (r) { return r.json(); }).then(function (d) { ALL = d; apply(); }).catch(function () { $("#hmore").hidden = true; });
})();
