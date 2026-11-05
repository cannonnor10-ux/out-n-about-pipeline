/* Out N About map: hikes, events, businesses. Demo tiles from OpenStreetMap (not for production). */
(function () {
  "use strict";
  var D = JSON.parse(document.getElementById("ona-data").textContent);
  var $ = function (s) { return document.querySelector(s); };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  var map = L.map("map", { zoomControl: false, attributionControl: true, maxZoom: 17 }).setView([37.2, -113.3], 9);
  L.control.zoom({ position: "bottomright" }).addTo(map);
  window.ONABASE = window.onaBase(map);

  var COLORS = { hikes: "#2f6f9f", events: "#b8461b", biz: "#1f6b45" };
  var EMO = { hikes: "🥾", events: "📅", biz: "🏪" };
  function pin(mode, sel) {
    return L.divIcon({ className: "", iconSize: [34, 42], iconAnchor: [17, 40],
      html: '<div class="mpin' + (sel ? " sel" : "") + '" style="--c:' + COLORS[mode] + '"><span>' + EMO[mode] + "</span></div>" });
  }
  var mode = "hikes", chip = "", q = "", layer = null, selMarker = null, approxLayer = null;
  var CHIPS = {
    hikes: [["", "All"], ["easy", "Easy"], ["moderate", "Moderate"], ["hard", "Hard"], ["dogs", "Dogs allowed"], ["short", "Under 2 mi"]],
    events: [["", "All"], ["today", "Today"], ["weekend", "This weekend"], ["free", "Free"]],
    biz: [["", "All"]].concat(Array.from(new Set(D.biz.map(function (b) { return b.cat; }))).sort().map(function (c) { return [c, c]; })),
  };
  var today = (function () { var p = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Denver" }).format(new Date()); return p; })();
  function match(it) {
    if (q && (it.name + " " + it.sub + " " + (it.venue || "")).toLowerCase().indexOf(q) < 0) return false;
    if (!chip) return true;
    if (mode === "hikes") {
      if (chip === "dogs") return it.dogs === true;
      if (chip === "short") return +it.miles < 2; return it.diff === chip;
    }
    if (mode === "events") { if (chip === "today") return it.date === today; if (chip === "weekend") return !!it.weekend; if (chip === "free") return !!it.free; }
    if (mode === "biz") return it.cat === chip;
    return true;
  }
  function saved(k) { try { return !!(JSON.parse(localStorage.getItem("ona.saved.v2") || "{}").items || {})[k]; } catch (e) { return false; } }
  function sameSpot(a, b) {
    return Math.abs(+a.lat - +b.lat) < 1e-5 && Math.abs(+a.lon - +b.lon) < 1e-5;
  }
  function eventsAt(it) {
    return D.events.filter(match).filter(function (x) { return sameSpot(x, it); });
  }
  function venueLabel(items) {
    var counts = {}, best = "", n = 0;
    items.forEach(function (it) {
      var v = (it.venue || "").trim();
      if (!v) return;
      counts[v] = (counts[v] || 0) + 1;
      if (counts[v] > n) { n = counts[v]; best = v; }
    });
    if (best) return best;
    var it = items[0] || {};
    var sub = (it.sub || "").trim();
    if (sub) return sub.split(",")[0].trim() || sub;
    return "This location";
  }
  function dayLabel(it) {
    if (it.day) return it.day;
    if (it.when) return String(it.when).split("·")[0].trim();
    return it.date || "";
  }
  function sortEvents(items) {
    return items.slice().sort(function (a, b) {
      if (a.date !== b.date) return a.date < b.date ? -1 : 1;
      var ha = a.hour == null ? 99 : +a.hour, hb = b.hour == null ? 99 : +b.hour;
      if (ha !== hb) return ha - hb;
      return String(a.when || "").localeCompare(String(b.when || "")) || String(a.name || "").localeCompare(String(b.name || ""));
    });
  }
  function tagHtml(it) {
    var t = it.cat ? '<span class="tag">' + esc(it.cat) + "</span>" : "";
    if (it.free) t += '<span class="tag free">Free</span>';
    return t;
  }
  function eventRow(it) {
    return '<a class="locrow" href="' + esc(it.url) + '"><div class="locrowm"><b>' + esc(it.name) + "</b>" +
      '<span class="small muted">' + esc(it.time || it.when || "") + "</span></div>" +
      '<div class="locrowt">' + tagHtml(it) + '<span class="locchev" aria-hidden="true">›</span></div></a>';
  }
  function seriesRow(first, dates) {
    var id = "sx-" + String(first.k || first.name).replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 40);
    var more = dates.slice(1);
    var list = more.map(function (d) {
      return '<a class="locsub" href="' + esc(d.url) + '"><span>' + esc(dayLabel(d)) + (d.time ? " · " + esc(d.time) : "") +
        '</span><span class="locchev" aria-hidden="true">›</span></a>';
    }).join("");
    return '<div class="locseries">' +
      '<a class="locrow" href="' + esc(first.url) + '"><div class="locrowm"><b>' + esc(first.name) + "</b>" +
      '<span class="small muted">Next: ' + esc(dayLabel(first)) + (first.time ? " · " + esc(first.time) : "") +
      " · " + dates.length + " dates</span></div>" +
      '<div class="locrowt">' + tagHtml(first) + '<span class="locchev" aria-hidden="true">›</span></div></a>' +
      (more.length ? '<button type="button" class="locexpand" data-exp="' + esc(id) + '" aria-expanded="false">Show all ' +
        dates.length + ' dates</button><div class="locdates" id="' + esc(id) + '" hidden>' + list + '</div>' : "") +
      "</div>";
  }
  function ensureLocSheet() {
    if ($("#locsheet")) return;
    var wrap = $(".mapwrap") || document.body;
    var dim = document.createElement("div");
    dim.id = "locdim"; dim.className = "locdim"; dim.hidden = true;
    var sh = document.createElement("div");
    sh.id = "locsheet"; sh.className = "locsheet"; sh.hidden = true; sh.setAttribute("role", "dialog");
    sh.setAttribute("aria-modal", "true"); sh.setAttribute("aria-label", "Events at this location");
    sh.innerHTML = '<div class="grab" id="locgrab" aria-hidden="true"></div>' +
      '<div class="lochead"><div style="flex:1;min-width:0"><h2 id="locvenue"></h2><p class="small muted" id="loccount"></p></div>' +
      '<button type="button" class="peekx" data-locx aria-label="Close">✕</button></div>' +
      '<div class="loclist" id="loclist"></div>';
    wrap.appendChild(dim); wrap.appendChild(sh);
    dim.addEventListener("click", closeLocSheet);
    sh.addEventListener("click", function (e) {
      if (e.target.closest("[data-locx]")) { closeLocSheet(); return; }
      var b = e.target.closest("[data-exp]");
      if (!b) return;
      var box = document.getElementById(b.getAttribute("data-exp"));
      if (!box) return;
      var open = box.hidden;
      box.hidden = !open;
      b.setAttribute("aria-expanded", open ? "true" : "false");
      b.textContent = open ? "Hide dates" : b.textContent.replace(/^Hide dates/, "Show all").replace(/^Show all/, "Show all");
      if (open) b.textContent = "Hide dates";
      else {
        var n = box.querySelectorAll("a").length + 1;
        b.textContent = "Show all " + n + " dates";
      }
    });
    var startY = null, startT = 0;
    function onStart(y) { startY = y; startT = sh.scrollTop; }
    function onMove(y, e) {
      if (startY == null) return;
      var dy = y - startY;
      if (startT <= 0 && dy > 0) {
        sh.style.transform = "translateY(" + Math.min(dy, 240) + "px)";
        if (e && e.cancelable) e.preventDefault();
      }
    }
    function onEnd(y) {
      if (startY == null) return;
      var dy = (y == null ? 0 : y) - startY;
      startY = null;
      sh.style.transform = "";
      if (dy > 90 && startT <= 0) closeLocSheet();
    }
    var grab = $("#locgrab");
    grab.addEventListener("touchstart", function (e) { onStart(e.touches[0].clientY); }, { passive: true });
    grab.addEventListener("touchmove", function (e) { onMove(e.touches[0].clientY, e); }, { passive: false });
    grab.addEventListener("touchend", function (e) { onEnd(e.changedTouches[0] && e.changedTouches[0].clientY); });
    sh.addEventListener("touchstart", function (e) { if (sh.scrollTop <= 0) onStart(e.touches[0].clientY); }, { passive: true });
    sh.addEventListener("touchmove", function (e) { onMove(e.touches[0].clientY, e); }, { passive: false });
    sh.addEventListener("touchend", function (e) { onEnd(e.changedTouches[0] && e.changedTouches[0].clientY); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !$("#locsheet").hidden) closeLocSheet(); });
  }
  function closeLocSheet() {
    var sh = $("#locsheet"), dim = $("#locdim");
    if (!sh || sh.hidden) return;
    sh.classList.remove("show"); if (dim) dim.classList.remove("show");
    document.body.classList.remove("locopen");
    setTimeout(function () {
      sh.hidden = true; if (dim) dim.hidden = true; sh.style.transform = "";
    }, 220);
    if (selMarker) { selMarker.setIcon(pin(mode, false)); selMarker = null; }
  }
  function openLocSheet(items) {
    ensureLocSheet();
    closePeek();
    items = sortEvents(items);
    var venue = venueLabel(items);
    $("#locvenue").textContent = venue;
    $("#loccount").textContent = items.length + " event" + (items.length === 1 ? "" : "s") + " here";
    var counts = {};
    items.forEach(function (it) { counts[it.name] = (counts[it.name] || 0) + 1; });
    var shown = {}, lastDay = null, html = "";
    items.forEach(function (it) {
      if (counts[it.name] >= 4) {
        if (shown[it.name]) return;
        shown[it.name] = true;
        var dates = items.filter(function (x) { return x.name === it.name; });
        if (it.date !== lastDay) { lastDay = it.date; html += '<div class="locday">' + esc(dayLabel(it)) + "</div>"; }
        html += seriesRow(it, dates);
        return;
      }
      if (it.date !== lastDay) { lastDay = it.date; html += '<div class="locday">' + esc(dayLabel(it)) + "</div>"; }
      html += eventRow(it);
    });
    $("#loclist").innerHTML = html || '<p class="small muted" style="padding:16px">No events at this spot.</p>';
    var sh = $("#locsheet"), dim = $("#locdim");
    sh.hidden = false; dim.hidden = false; sh.scrollTop = 0;
    document.body.classList.add("locopen");
    requestAnimationFrame(function () { sh.classList.add("show"); dim.classList.add("show"); });
  }
  function peek(it) {
    closeLocSheet();
    var p = $("#peek"), body = "";
    var heart = '<button class="heart' + (saved(it.save.k) ? " on" : "") + '" data-save="' + esc(JSON.stringify(it.save)) + '" aria-label="Save ' + esc(it.name) + '"><svg class="i" viewBox="0 0 24 24"><path d="M12 20.5s-7.5-4.6-9.4-9.4A5.2 5.2 0 0 1 12 6.3a5.2 5.2 0 0 1 9.4 4.8c-1.9 4.8-9.4 9.4-9.4 9.4z"/></svg></button>';
    if (mode === "hikes") {
      body = '<p class="micro" style="color:var(--sky-ink)">🥾 ' + esc(it.sub) + "</p><h3>" + esc(it.name) + '</h3><div class="pstats"><span><b>' + esc(it.difficulty) + "</b>Level</span><span><b>" + it.miles + " mi</b>" + (it.est ? "Distance (est.)" : "Distance") + "</span><span><b>" + (it.gain != null ? it.gain.toLocaleString() + " ft" : "-") + "</b>Climb" + (it.gainest ? " (est.)" : "") + "</span></div>" +
        '<div class="row gap8"><a class="btn outline" style="flex:1" href="' + esc(it.dir) + '" target="_blank" rel="noopener">Directions</a><a class="btn primary" style="flex:1.2" href="' + esc(it.url) + '">Hike details</a></div>';
    } else if (mode === "events") {
      body = '<p class="micro ink">📅 ' + esc(it.cat) + (it.free ? " · Free" : "") + "</p><h3>" + esc(it.name) + '</h3><p class="small muted" style="margin:2px 0 10px">' + esc(it.when) + " · " + esc(it.sub) + "</p>" +
        '<div class="row gap8">' + (it.dir ? '<a class="btn outline" style="flex:1" href="' + esc(it.dir) + '" target="_blank" rel="noopener">Directions</a>' : "") + '<a class="btn primary" style="flex:1.2" href="' + esc(it.url) + '">Event details</a></div>';
    } else {
      body = '<p class="micro" style="color:var(--ok-ink)">🏪 ' + esc(it.sub) + "</p><h3>" + esc(it.name) + '</h3><p class="small" style="margin:2px 0 10px;font-weight:700;color:var(--coral-ink)">' + esc(it.perk) + '</p><div class="row gap8"><a class="btn primary block" href="' + esc(it.url) + '">See sample listing</a></div>';
    }
    p.innerHTML = '<button class="peekx" aria-label="Close" data-peekx>✕</button><div class="peekhead"><div style="flex:1;min-width:0">' + body.split('<div class="row gap8">')[0] + "</div>" + heart + "</div>" + '<div class="row gap8">' + body.split('<div class="row gap8">').slice(1).join('<div class="row gap8">');
    p.hidden = false; document.body.classList.add("peeking");
  }
  function closePeek() { $("#peek").hidden = true; document.body.classList.remove("peeking"); if (selMarker) { selMarker.setIcon(pin(mode, false)); selMarker = null; } }
  $("#peek").addEventListener("click", function (e) { if (e.target.closest("[data-peekx]")) closePeek(); });
  map.on("click", function () { closePeek(); closeLocSheet(); });

  function openFromMarkers(markers) {
    var items = markers.map(function (m) { return m._onaItem; }).filter(Boolean);
    if (!items.length) return false;
    if (mode === "events" && items.length > 1) {
      var keys = {};
      items.forEach(function (it) { keys[(+it.lat).toFixed(5) + "," + (+it.lon).toFixed(5)] = 1; });
      if (Object.keys(keys).length === 1) { openLocSheet(items); return true; }
      // At max zoom a mixed cluster would have spiderfied; list them by date instead.
      if (map.getZoom() >= map.getMaxZoom() - 0.1) { openLocSheet(items); return true; }
    }
    return false;
  }

  function draw(fit) {
    if (layer) map.removeLayer(layer);
    closePeek(); closeLocSheet();
    var clusterOpts = {
      showCoverageOnHover: false, maxClusterRadius: 46,
      iconCreateFunction: function (c) { return L.divIcon({ className: "", iconSize: [40, 40], html: '<div class="mclu" style="--c:' + COLORS[mode] + '">' + c.getChildCount() + "</div>" }); }
    };
    if (mode === "events") {
      // We handle cluster taps ourselves so a shared pin opens a sheet, not the spider/web.
      clusterOpts.spiderfyOnMaxZoom = false;
      clusterOpts.zoomToBoundsOnClick = false;
    }
    layer = L.markerClusterGroup(clusterOpts);
    if (mode === "events") {
      layer.on("clusterclick", function (ev) {
        L.DomEvent.stop(ev);
        var cluster = ev.layer;
        var markers = cluster.getAllChildMarkers();
        var items = markers.map(function (m) { return m._onaItem; }).filter(Boolean);
        if (items.length < 2) {
          if (items.length === 1) peek(items[0]);
          return;
        }
        var keys = {};
        items.forEach(function (it) { keys[(+it.lat).toFixed(5) + "," + (+it.lon).toFixed(5)] = 1; });
        var same = Object.keys(keys).length === 1;
        var atMax = map.getZoom() >= map.getMaxZoom() - 0.1;
        var b = cluster.getBounds();
        var tiny = b.isValid() && (b.getNorth() - b.getSouth()) < 0.0003 && (b.getEast() - b.getWest()) < 0.0003;
        if (same || atMax || tiny) openLocSheet(items);
        else cluster.zoomToBounds({ padding: [28, 28], maxZoom: map.getMaxZoom() });
      });
    }
    var list = (mode === "hikes" ? D.hikes : mode === "events" ? D.events : D.biz).filter(match);
    list.forEach(function (it) {
      var m = L.marker([it.lat, it.lon], { icon: pin(mode, false), title: it.name, keyboard: true });
      m._onaItem = it;
      m.on("click", function (ev) {
        L.DomEvent.stopPropagation(ev);
        if (mode === "events") {
          var sibs = eventsAt(it);
          if (sibs.length > 1) {
            if (selMarker) selMarker.setIcon(pin(mode, false));
            selMarker = m; m.setIcon(pin(mode, true));
            openLocSheet(sibs);
            return;
          }
        }
        if (selMarker) selMarker.setIcon(pin(mode, false));
        selMarker = m; m.setIcon(pin(mode, true)); peek(it);
      });
      layer.addLayer(m);
    });
    map.addLayer(layer);
    // town-only events: one faint dashed circle per town, never a pin
    if (approxLayer) { map.removeLayer(approxLayer); approxLayer = null; }
    if (mode === "events" && D.events_approx && D.events_approx.length) {
      var byTown = {};
      D.events_approx.filter(match).forEach(function (it) { var t = it.town + "|" + it.alat + "|" + it.alon; (byTown[t] = byTown[t] || []).push(it); });
      approxLayer = L.layerGroup();
      Object.keys(byTown).forEach(function (t) {
        var its = byTown[t], a = its[0];
        var c = L.circleMarker([a.alat, a.alon], { radius: 24, color: "#b8461b", weight: 1.5, dashArray: "4 5", opacity: 0.55, fillColor: "#b8461b", fillOpacity: 0.07, className: "approxcircle" });
        var html = '<div class="approxpop"><b>Approximate location, town only</b><br><span class="small muted">' + esc(a.town) + ": " + its.length + " event" + (its.length > 1 ? "s" : "") + " without an exact spot</span><ul>" +
          its.slice(0, 8).map(function (i) { return '<li><a href="' + esc(i.url) + '">' + esc(i.name) + "</a> <span class=\"muted\">" + esc(i.when) + "</span></li>"; }).join("") + (its.length > 8 ? "<li>and " + (its.length - 8) + " more in the Events list</li>" : "") + "</ul></div>";
        c.bindPopup(html, { maxWidth: 260 });
        c.bindTooltip("Approximate location, town only (" + its.length + ")", { permanent: false, direction: "top", className: "approxtip" });
        approxLayer.addLayer(c);
      });
      approxLayer.addTo(map);
    }
    var total = (mode === "hikes" ? D.hikes : mode === "events" ? D.events : D.biz).length;
    var label = { hikes: "hikes", events: "events with a map pin", biz: "sample businesses" }[mode];
    $("#mcount").textContent = list.length + " of " + total + " " + label +
      (mode === "events" && D.events_unpinned ? " · " + D.events_unpinned + " approx. (dashed rings)" : "");
    $("#mcount").classList.toggle("warn", mode === "events");
    if (fit && list.length) map.fitBounds(L.latLngBounds(list.map(function (i) { return [i.lat, i.lon]; })).pad(0.12), { maxZoom: 12 });
  }
  function chips() {
    $("#mchips").innerHTML = CHIPS[mode].map(function (c) { return '<button class="chip' + (c[0] === chip ? " on" : "") + '" data-mc="' + esc(c[0]) + '">' + esc(c[1]) + "</button>"; }).join("");
  }
  $("#mchips").addEventListener("click", function (e) { var b = e.target.closest("[data-mc]"); if (!b) return; chip = b.dataset.mc; chips(); draw(true); });
  function setMode(m) {
    mode = m; chip = "";
    document.querySelectorAll(".seg button").forEach(function (b) { var on = b.dataset.mode === m; b.classList.toggle("on", on); b.setAttribute("aria-selected", on); });
    history.replaceState(null, "", "#" + m); chips(); draw(true);
  }
  document.querySelectorAll(".seg button").forEach(function (b) { b.addEventListener("click", function () { setMode(b.dataset.mode); }); });
  var t; $("#mq").addEventListener("input", function (e) { clearTimeout(t); t = setTimeout(function () { q = e.target.value.trim().toLowerCase(); draw(true); }, 150); });
  $("#locate").addEventListener("click", function () {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(function (p) {
      var ll = [p.coords.latitude, p.coords.longitude];
      L.circleMarker(ll, { radius: 8, color: "#fff", weight: 3, fillColor: "#2f6f9f", fillOpacity: 1 }).addTo(map);
      map.setView(ll, 11);
    }, function () { var tt = document.getElementById("toast"); if (tt) { tt.textContent = "Location is off. Showing all of southern Utah"; tt.classList.add("show"); setTimeout(function () { tt.classList.remove("show"); }, 2200); } });
  });
  document.addEventListener("click", function () { setTimeout(function () { if (window.ONA) { var h = document.querySelector("#peek [data-save]"); if (h) { var p = JSON.parse(h.getAttribute("data-save")); h.classList.toggle("on", saved(p.k)); } } }, 0); });
  // route lines: fetched once, only when hikes are shown and zoomed in (keeps the first load small)
  var LINES = null, lineLayer = L.layerGroup().addTo(map), loadingLines = false;
  function drawLines() {
    lineLayer.clearLayers();
    if (mode !== "hikes" || map.getZoom() < 11) return;
    if (!LINES) {
      if (loadingLines) return; loadingLines = true;
      fetch("/assets/hike-lines.json").then(function (r) { return r.json(); }).then(function (d) { LINES = d; drawLines(); }).catch(function () {});
      return;
    }
    var b = map.getBounds().pad(0.2), ok = {};
    D.hikes.filter(match).forEach(function (h) { ok[h.k] = 1; });
    LINES.forEach(function (x) {
      if (!ok[x[0]]) return;
      var p = x[1], inb = false;
      for (var i = 0; i < p.length; i += 4) { if (b.contains(p[i])) { inb = true; break; } }
      if (inb) L.polyline(p, { color: "#b8461b", weight: 3, opacity: 0.85, interactive: false }).addTo(lineLayer);
    });
  }
  map.on("moveend", drawLines);
  var _draw = draw; draw = function (fit) { _draw(fit); drawLines(); };
  var h = location.hash.slice(1);
  setMode(["hikes", "events", "biz"].indexOf(h) >= 0 ? h : "hikes");
  window.ONAMAP = { map: map, setMode: setMode, openLocSheet: openLocSheet, closeLocSheet: closeLocSheet };
})();
