/* Out N About site. Dates and times arrive pre-formatted from build.py in each
   event's own time zone; this file never converts event times (no UTC flash). */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var PAGE = document.body.getAttribute("data-page");
  var DATA = (function () { var n = document.getElementById("ona-data"); return n ? JSON.parse(n.textContent) : null; })();
  var KEY = "ona.saved.v2";
  var PUBLIC = document.body.getAttribute("data-public") === "1";

  // ---------------- store ----------------
  function load() {
    var st;
    try { st = JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { st = null; }
    if (!st || typeof st !== "object") st = { items: {}, chk: {} };
    st.items = st.items || {}; st.chk = st.chk || {};
    try { // migrate the v1 prototype list
      var v1 = JSON.parse(localStorage.getItem("ona.saved.v1") || "[]");
      if (Array.isArray(v1) && v1.length) {
        v1.forEach(function (s) { var k = "event:" + s.id; if (!st.items[k]) st.items[k] = { k: k, type: "event", title: s.title, sub: s.short + " · " + s.place, url: s.url, src: s.url, date: s.date, list: "want", added: s.saved_at }; });
        localStorage.removeItem("ona.saved.v1"); save(st);
      }
    } catch (e) { /* ignore */ }
    return st;
  }
  function save(st) { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) { toast("Could not save on this device"); } }
  function items(st) {
    // Keep old saves on the device, but never show sample businesses on the public site.
    return Object.keys(st.items).map(function (k) { return st.items[k]; }).filter(function (i) { return !PUBLIC || i.type !== "biz"; });
  }

  function toggle(payload) {
    var st = load(), k = payload.k;
    if (st.items[k]) { delete st.items[k]; toast("Removed from Saved"); }
    else { payload.list = "want"; payload.added = new Date().toISOString(); st.items[k] = payload; toast("Saved to Want to do"); }
    save(st); paint();
  }
  function setList(k, list) {
    var st = load(); if (!st.items[k]) return;
    st.items[k].list = list; if (list === "done") st.items[k].done_at = new Date().toISOString();
    save(st); paint();
    toast(list === "done" ? "Nice! Marked done" : list === "weekend" ? "Moved to This weekend" : "Moved to Want to do");
  }

  // ---------------- toast ----------------
  var tt;
  function toast(msg) { var t = $("#toast"); if (!t) return; t.textContent = msg; t.classList.add("show"); clearTimeout(tt); tt = setTimeout(function () { t.classList.remove("show"); }, 2200); }

  // ---------------- paint saved state everywhere ----------------
  function paint() {
    var st = load(), all = items(st);
    $$("[data-save]").forEach(function (b) {
      var p; try { p = JSON.parse(b.getAttribute("data-save")); } catch (e) { return; }
      var on = !!st.items[p.k];
      b.classList.toggle("on", on); b.setAttribute("aria-pressed", on ? "true" : "false");
      var l = $("[data-save-label]", b); if (l) l.textContent = on ? "Saved" : "Save";
    });
    $$("[data-saved-count]").forEach(function (b) { b.textContent = all.length; b.hidden = all.length === 0; });
    var card = $("[data-saved-card]");
    if (card) {
      card.hidden = all.length === 0;
      if (all.length) {
        var wk = all.filter(function (i) { return i.list === "weekend"; });
        $("[data-saved-title]", card).textContent = wk.length ? wk.length + " saved this weekend" : all.length + " saved";
        var f = (wk[0] || all[0]);
        $("[data-saved-sub]", card).textContent = f.title + (all.length > 1 ? " + " + (all.length - 1) + " more" : "");
      }
    }
    if (PAGE === "saved") renderSaved(st);
    if (PAGE === "events" && current) paintSheetSave();
  }

  document.addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-save]");
    if (b) { ev.preventDefault(); ev.stopPropagation(); try { toggle(JSON.parse(b.getAttribute("data-save"))); } catch (e) { /* bad payload */ } return; }
    var s = ev.target.closest("[data-share-url]");
    if (s) { ev.preventDefault(); share(s.getAttribute("data-share-title"), s.getAttribute("data-share-url")); return; }
    var c = ev.target.closest("[data-ics]");
    if (c) { ev.preventDefault(); ics(JSON.parse(c.getAttribute("data-ics"))); return; }
    var ig = ev.target.closest("[data-ig-share]");
    if (ig) { ev.preventDefault(); igShare(ig.getAttribute("data-ig-share"), ig.getAttribute("data-ig-name")); return; }
    var bk = ev.target.closest("[data-back]");
    if (bk && history.length > 1 && document.referrer && new URL(document.referrer).origin === location.origin) { ev.preventDefault(); history.back(); }
  }, true);

  // ---------------- share, calendar, instagram ----------------
  function share(title, url) {
    if (navigator.share) { navigator.share({ title: title, text: title + " on Out N About", url: url }).catch(function () {}); return; }
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(function () { toast("Link copied"); }, function () { prompt("Copy this link", url); });
    else prompt("Copy this link", url);
    window.__lastShare = url;
  }
  function icsEscape(s) { return String(s || "").replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n"); }
  function fold(line) { var out = ""; while (line.length > 74) { out += line.slice(0, 74) + "\r\n "; line = line.slice(74); } return out + line; }
  function ics(e) {
    var now = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+Z$/, "Z");
    var L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Out N About Southern Utah//Events//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
      "BEGIN:VEVENT", "UID:" + e.id + "@outnabout", "DTSTAMP:" + now];
    if (e.all_day) { L.push("DTSTART;VALUE=DATE:" + e.start); if (e.end) L.push("DTEND;VALUE=DATE:" + e.end); }
    else { L.push("DTSTART:" + e.start); if (e.end && e.end > e.start) L.push("DTEND:" + e.end); }
    L.push("SUMMARY:" + icsEscape(e.title), "LOCATION:" + icsEscape(e.location), "URL:" + (e.page || e.url),
      "DESCRIPTION:" + icsEscape((e.desc ? e.desc + "\n\n" : "") + "Out N About: " + (e.page || "") + "\nOriginal listing: " + e.url), "END:VEVENT", "END:VCALENDAR");
    var text = L.map(fold).join("\r\n") + "\r\n";
    window.__lastIcs = text;
    var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/calendar;charset=utf-8" }));
    a.download = String(e.title).replace(/[^\w]+/g, "-").replace(/^-|-$/g, "").slice(0, 60) + ".ics";
    document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    toast("Calendar file ready");
  }
  function igShare(src, name) {
    fetch(src).then(function (r) { return r.blob(); }).then(function (blob) {
      var file = new File([blob], name, { type: "image/png" });
      if (navigator.canShare && navigator.canShare({ files: [file] })) return navigator.share({ files: [file], title: name });
      var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove();
      toast("Image downloaded. Post it from Instagram");
    }).catch(function () { toast("Could not load the image"); });
  }

  // ---------------- events list + sheet ----------------
  var current = null;
  function paintSheetSave() {
    var b = $('.act[data-act="save"]'); if (!b || !current) return;
    var on = !!load().items["event:" + current.id]; b.classList.toggle("on", on); $("span", b).textContent = on ? "Saved" : "Save";
  }
  function payloadFor(e) { return { k: "event:" + e.id, type: "event", title: e.title, sub: e.short + " · " + e.place, url: e.path, date: e.date, cat: e.cat, scene: e.scene, ics: e.ics, src: e.url }; }
  function initEvents() {
    var EV = DATA.events, sheet = $("#sheet"), dim = $("#dim"), list = $("#list");
    function set(id, v) { var n = document.getElementById(id); if (n) n.textContent = v || ""; }
    // Pages built before .sheetbody scrolled the whole shell, so the fixed CTA covered About.
    if (sheet && !$(".sheetbody", sheet)) {
      var body = document.createElement("div");
      body.className = "sheetbody";
      var cta = $(".sheetcta", sheet);
      while (sheet.firstChild && sheet.firstChild !== cta) body.appendChild(sheet.firstChild);
      sheet.insertBefore(body, cta || null);
    }
    function sheetScroller() { return $(".sheetbody", sheet) || sheet; }
    // Size the shell to the visible viewport so mobile browser chrome does not cover the footer.
    function fitSheet() {
      if (!sheet || sheet.hidden) return;
      var vv = window.visualViewport, top = 48;
      var visibleBottom = vv ? vv.offsetTop + vv.height : window.innerHeight;
      var h = Math.round(visibleBottom - top);
      if (h < 280) h = 280;
      sheet.style.maxHeight = h + "px";
    }
    function open(id) {
      var e = EV[id]; if (!e) return; current = e;
      $$("#s-hero svg.scene").forEach(function (n) { n.remove(); });
      $("#s-hero").insertAdjacentHTML("afterbegin", '<svg class="scene" viewBox="0 0 320 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><use href="#sky-' + e.scene + '"/></svg>');
      set("s-cat", e.emoji + " " + e.cat_label); set("s-title", e.title);
      var tg = (e.free ? '<span class="tag free">Free</span>' : "") + (e.family ? '<span class="tag fam">Family</span>' : "");
      $("#s-tags").innerHTML = tg; $("#s-tags").hidden = !tg;
      set("s-day", e.day_long); set("s-range", e.range); set("s-venue", e.venue || e.town || "Location not given");
      set("s-town", [e.town, e.state].filter(Boolean).join(", ")); set("s-desc", e.desc); $("#s-about").hidden = !e.desc;
      set("s-src", "From " + e.source); set("s-fetched", "Fetched " + e.fetched + (e.url_kind === "listing" ? " · links to the source's event list" : ""));
      $("#s-orig").href = e.url; $("#s-cta").href = e.path + "#share";
      var d = $('[data-act="dir"]', sheet); if (e.directions) { d.href = e.directions; d.hidden = false; } else d.hidden = true;
      sheet.hidden = false; dim.hidden = false;
      fitSheet();
      requestAnimationFrame(function () { sheet.classList.add("show"); dim.classList.add("show"); fitSheet(); });
      sheetScroller().scrollTop = 0; document.body.style.overflow = "hidden"; history.replaceState(null, "", "#e=" + id); paintSheetSave();
    }
    function close() {
      sheet.classList.remove("show"); dim.classList.remove("show"); document.body.style.overflow = "";
      setTimeout(function () { sheet.hidden = true; dim.hidden = true; }, 220); current = null;
      history.replaceState(null, "", location.pathname);
    }
    sheet.addEventListener("click", function (ev) {
      var b = ev.target.closest("[data-act],[data-close]"); if (!b || !current) return;
      if (b.hasAttribute("data-close")) return close();
      var a = b.getAttribute("data-act");
      if (a === "save") toggle(payloadFor(current));
      else if (a === "share") share(current.title, location.origin + current.path);
      else if (a === "ics") ics(Object.assign({ id: current.id, title: current.title, desc: current.desc, url: current.url, page: location.origin + current.path }, current.ics));
    });
    dim.addEventListener("click", close);
    document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && current) close(); });
    window.addEventListener("resize", fitSheet);
    if (window.visualViewport) {
      window.visualViewport.addEventListener("resize", fitSheet);
      window.visualViewport.addEventListener("scroll", fitSheet);
    }
    list.addEventListener("click", function (ev) {
      var r = ev.target.closest(".ev"); if (!r || ev.target.closest("[data-save]")) return;
      if (ev.metaKey || ev.ctrlKey) return; ev.preventDefault(); open(r.dataset.id);
    });

    var state = { day: null, when: null, town: "", free: false, family: false, cat: null, q: "" };
    var t = new Date(DATA.today + "T12:00:00"), wd = t.getDay(), toFri = wd === 0 ? -2 : wd === 6 ? -1 : 5 - wd, WK = [];
    for (var i = 0; i < 3; i++) { var d = new Date(t); d.setDate(t.getDate() + toFri + i); WK.push(d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0")); }
    function apply() {
      var shown = 0, groups = {};
      $$(".ev", list).forEach(function (r) {
        var dd = r.dataset.date, ok = true;
        if (state.day && dd !== state.day) ok = false;
        if (state.when === "today" && dd !== DATA.today) ok = false;
        if (state.when === "weekend" && WK.indexOf(dd) < 0) ok = false;
        if (state.town && r.dataset.etown !== state.town) ok = false;
        if (state.free && r.dataset.free !== "1") ok = false;
        if (state.family && r.dataset.family !== "1") ok = false;
        if (state.cat && r.dataset.cat !== state.cat) ok = false;
        if (state.q && r.dataset.q.indexOf(state.q) < 0) ok = false;
        r.hidden = !ok; if (ok) { shown++; groups[dd] = 1; }
      });
      $$("[data-group]", list).forEach(function (g) { g.hidden = !groups[g.dataset.group]; });
      var nm = $("#nomatch"); if (nm) nm.hidden = shown > 0 || !Object.keys(EV).length;
      var lab = state.day ? $('.d[data-day="' + state.day + '"]').getAttribute("aria-label") : state.when === "today" ? "Today" : state.when === "weekend" ? "This weekend" : "All upcoming";
      $("#count").textContent = shown + " event" + (shown === 1 ? "" : "s") + " · " + lab;
      $$(".d").forEach(function (b) { var on = b.dataset.day === state.day; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); });
      $$("[data-when]").forEach(function (b) { b.classList.toggle("on", b.dataset.when === state.when); });
      $$("[data-flag]").forEach(function (b) { b.classList.toggle("on", !!state[b.dataset.flag]); });
      $$("button[data-town]").forEach(function (b) { b.classList.toggle("on", b.dataset.town === state.town); });
      var cc = $("[data-cat-clear]");
      if (cc) { cc.hidden = !state.cat; if (state.cat) { var e0 = Object.values(EV).find(function (e) { return e.cat === state.cat; }); cc.textContent = (e0 ? e0.emoji + " " + e0.cat_label : state.cat) + " ✕"; } }
    }
    $$(".d").forEach(function (b) { b.addEventListener("click", function () { state.day = state.day === b.dataset.day ? null : b.dataset.day; state.when = null; apply(); }); });
    $$("[data-when]").forEach(function (b) { b.addEventListener("click", function () { state.when = state.when === b.dataset.when ? null : b.dataset.when; state.day = null; apply(); }); });
    $$("[data-flag]").forEach(function (b) { b.addEventListener("click", function () { state[b.dataset.flag] = !state[b.dataset.flag]; apply(); }); });
    $$("button[data-town]").forEach(function (b) { b.addEventListener("click", function () { state.town = b.dataset.town; apply(); }); });
    var cc = $("[data-cat-clear]"); if (cc) cc.addEventListener("click", function () { state.cat = null; apply(); });
    var q = $("#q"); q.addEventListener("input", function () { state.q = q.value.trim().toLowerCase(); apply(); });
    var h = location.hash.slice(1), m;
    if ((m = h.match(/^e=(.+)$/))) open(decodeURIComponent(m[1]));
    else if ((m = h.match(/^when=(today|weekend)$/))) state.when = m[1];
    else if ((m = h.match(/^cat=([\w-]+)$/))) state.cat = m[1];
    else if (h === "search") setTimeout(function () { q.focus(); }, 50);
    apply();
  }

  // ---------------- saved page ----------------
  var activeList = "want";
  var BADGES = [
    { id: "first", emo: "🌟", name: "First save", goal: 1, count: function (a) { return a.length; } },
    { id: "hike1", emo: "🥾", name: "First hike", goal: 1, count: function (a) { return a.filter(function (i) { return i.type === "trail" && i.list === "done"; }).length; } },
    { id: "hike3", emo: "🏜️", name: "Trail explorer", goal: 3, count: function (a) { return a.filter(function (i) { return i.type === "trail" && i.list === "done"; }).length; } },
    { id: "wk", emo: "📅", name: "Weekend planner", goal: 3, count: function (a) { return a.filter(function (i) { return i.list === "weekend"; }).length; } },
    { id: "ev3", emo: "🎟️", name: "Out N About regular", goal: 3, count: function (a) { return a.filter(function (i) { return i.type === "event" && i.list === "done"; }).length; } },
    { id: "local", emo: "🧡", name: "Local fan", goal: 1, count: function (a) { return a.filter(function (i) { return i.type === "biz"; }).length; } },
  ].filter(function (b) { return !PUBLIC || b.id !== "local"; });
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function renderSaved(st) {
    var all = items(st), earned = 0;
    $("#badges").innerHTML = BADGES.map(function (b) {
      var n = Math.min(b.count(all), b.goal), ok = n >= b.goal; if (ok) earned++;
      return '<div class="badgei ' + (ok ? "on" : "") + '"><div class="medal">' + (ok ? b.emo : "🔒") + '</div><b>' + esc(b.name) + '</b><span>' + (ok ? "Earned" : n + " of " + b.goal) + "</span></div>";
    }).join("");
    $("#badgecount").textContent = earned + " of " + BADGES.length + " earned";
    ["want", "weekend", "done"].forEach(function (l) { $('[data-n="' + l + '"]').textContent = all.filter(function (i) { return i.list === l; }).length; });
    $$(".segtabs button").forEach(function (b) { b.classList.toggle("on", b.dataset.list === activeList); });
    var rows = all.filter(function (i) { return i.list === activeList; }).sort(function (a, b) { return String(a.date || "9").localeCompare(String(b.date || "9")); });
    $("#savedempty").hidden = rows.length > 0;
    var kind = { event: "📅 Event", trail: "🥾 Hike", biz: "🧡 Sample business" };
    $("#savedlist").innerHTML = rows.map(function (i) {
      var mv = ["want", "weekend", "done"].filter(function (l) { return l !== i.list; }).map(function (l) {
        return '<button class="mini" data-move="' + esc(i.k) + '" data-to="' + l + '">' + (l === "done" ? "✓ Done" : l === "weekend" ? "This weekend" : "Want to do") + "</button>";
      }).join("");
      var cal = i.type === "event" && i.ics ? '<button class="mini" data-ics=\'' + esc(JSON.stringify(Object.assign({ id: i.k.slice(6), title: i.title, url: i.src, page: location.origin + i.url }, i.ics))) + '\'>+ Calendar</button>' : "";
      return '<div class="ev saved" data-k="' + esc(i.k) + '"><a class="thumb" href="' + esc(i.url) + '"><svg class="scene" viewBox="0 0 320 200" preserveAspectRatio="xMidYMid slice"><use href="#sky-' + esc(i.scene || "day") + '"/></svg></a>' +
        '<div class="evb"><div class="micro" style="color:' + (i.type === "event" ? "var(--coral-ink)" : "var(--sky-ink)") + '">' + kind[i.type] + "</div><a href=\"" + esc(i.url) + '"><h3>' + esc(i.title) + '</h3></a><div class="small muted">' + esc(i.sub) + '</div><div class="minis">' + mv + cal + '<button class="mini ghost" data-remove="' + esc(i.k) + '">Remove</button></div></div></div>';
    }).join("");
  }
  function initSaved() {
    $$(".segtabs button").forEach(function (b) { b.addEventListener("click", function () { activeList = b.dataset.list; renderSaved(load()); }); });
    $("#savedlist").addEventListener("click", function (ev) {
      var m = ev.target.closest("[data-move]"); if (m) return setList(m.dataset.move, m.dataset.to);
      var r = ev.target.closest("[data-remove]"); if (r) { var st = load(); delete st.items[r.dataset.remove]; save(st); paint(); toast("Removed"); }
    });
    if (location.hash === "#weekend" || location.hash === "#done") activeList = location.hash.slice(1);
  }

  // ---------------- trail checklist ----------------
  function initChecklist() {
    var boxes = $$("[data-chk]"); if (!boxes.length) return;
    var slug = boxes[0].dataset.chk, st = load(), on = st.chk[slug] || [];
    function count() { var n = boxes.filter(function (b) { return b.checked; }).length; $("[data-chk-count]").textContent = n + " of " + boxes.length + " packed"; }
    boxes.forEach(function (b) {
      b.checked = on.indexOf(+b.value) >= 0;
      b.addEventListener("change", function () { var s = load(); s.chk[slug] = boxes.filter(function (x) { return x.checked; }).map(function (x) { return +x.value; }); save(s); count(); });
    });
    count();
  }

  // ---------------- live NWS ----------------
  function fmtTime(d, tz) {
    try { return new Intl.DateTimeFormat("en-US", { timeZone: tz, month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short" }).format(d); }
    catch (e) { return d.toISOString(); }
  }
  function nwsGet(url) {
    return fetch(url, { headers: { Accept: "application/geo+json" } }).then(function (r) { if (!r.ok) throw new Error("NWS " + r.status); return r.json(); });
  }
  function initNws() {
    $$("[data-nws]").forEach(function (box) {
      if (!navigator.onLine) return;
      var pt = box.dataset.nws, tz = box.dataset.tz, compact = box.dataset.compact === "1";
      var pts = nwsGet("https://api.weather.gov/points/" + pt).then(function (p) { return nwsGet(p.properties.forecast); });
      var al = nwsGet("https://api.weather.gov/alerts/active?point=" + pt);
      Promise.allSettled([pts, al]).then(function (r) {
        var f = r[0].status === "fulfilled" ? r[0].value : null, a = r[1].status === "fulfilled" ? r[1].value : null;
        if (!f && !a) return; // keep the build snapshot or the fallback message
        var html = "";
        if (a) {
          var feats = a.features || [];
          html += feats.length ? feats.slice(0, 3).map(function (x) { return '<div class="alert flood"><svg class="i" viewBox="0 0 24 24"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01"/></svg><div><b>' + esc(x.properties.event) + "</b>" + esc(x.properties.headline || "") + "</div></div>"; }).join("")
            : '<div class="alert ok"><svg class="i" viewBox="0 0 24 24"><path d="M20 6 9 17l-5-5"/></svg><div><b>No active NWS alerts</b>for ' + esc(box.dataset.place) + "</div></div>";
        }
        if (f) {
          html += '<div class="wxrow">' + f.properties.periods.slice(0, compact ? 2 : 4).map(function (p) { return '<div class="wxp"><b>' + esc(p.name) + "</b><span>" + p.temperature + "°" + p.temperatureUnit + "</span><em>" + esc(p.shortForecast) + "</em></div>"; }).join("") + "</div>";
        } else {
          var old = $(".wxrow", box); if (old) html += old.outerHTML;
        }
        html += '<p class="wxsrc">National Weather Service · <span data-nws-label>Live, fetched ' + fmtTime(new Date(), tz) + "</span></p>";
        box.innerHTML = html; box.dataset.live = "1";
      });
    });
  }

  // ---------------- local filter ----------------
  function initLocal() {
    var cat = "", q = "";
    function apply() { $$(".biz").forEach(function (b) { b.hidden = (cat && b.dataset.bcat !== cat) || (q && b.dataset.q.indexOf(q) < 0); }); $$("[data-bc]").forEach(function (c) { c.classList.toggle("on", c.dataset.bc === cat); }); }
    $$("[data-bc]").forEach(function (c) { c.addEventListener("click", function () { cat = c.dataset.bc; apply(); }); });
    $("#lq").addEventListener("input", function (e) { q = e.target.value.trim().toLowerCase(); apply(); });
  }

  // ---------------- cookie-free click counts ----------------
  // Only runs when the build set data-count (a Supabase count_click RPC). Sends a medium (bio, story, reel or direct),
  // a link id and nothing else: no cookies, no storage, no ids, no referrer.
  function initCount() {
    var url = document.body.getAttribute("data-count"), key = document.body.getAttribute("data-count-key");
    if (!url) return;
    var m = (new URLSearchParams(location.search).get("utm_medium") || "").toLowerCase();
    if (["bio", "story", "reel"].indexOf(m) < 0) m = "direct";
    function send(link) {
      try {
        fetch(url, { method: "POST", keepalive: true, credentials: "omit", referrerPolicy: "no-referrer",
          headers: { "Content-Type": "application/json", apikey: key, Authorization: "Bearer " + key },
          body: JSON.stringify({ p_medium: m, p_link: String(link).slice(0, 80) }) }).catch(function () {});
      } catch (e) {}
    }
    if (PAGE === "links") send("view:links");
    document.addEventListener("click", function (ev) {
      var a = ev.target.closest && ev.target.closest("[data-cl]");
      if (a) send(a.getAttribute("data-cl"));
    }, true);
  }

  if (PAGE === "events" && DATA) initEvents();
  if (PAGE === "saved") initSaved();
  if (PAGE === "trail") initChecklist();
  if (PAGE === "local") initLocal();
  initNws();
  initCount();
  paint();
  if ("serviceWorker" in navigator) window.addEventListener("load", function () { navigator.serviceWorker.register("/sw.js").catch(function () {}); });
  window.ONA = { load: load, toggle: toggle, setList: setList, ics: ics, paint: paint };
})();
