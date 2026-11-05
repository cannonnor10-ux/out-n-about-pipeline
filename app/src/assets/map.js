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
    if (q && (it.name + " " + it.sub).toLowerCase().indexOf(q) < 0) return false;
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
  function peek(it) {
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
  map.on("click", closePeek);

  function draw(fit) {
    if (layer) map.removeLayer(layer);
    closePeek();
    layer = L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 46,
      iconCreateFunction: function (c) { return L.divIcon({ className: "", iconSize: [40, 40], html: '<div class="mclu" style="--c:' + COLORS[mode] + '">' + c.getChildCount() + "</div>" }); } });
    var list = (mode === "hikes" ? D.hikes : mode === "events" ? D.events : D.biz).filter(match);
    list.forEach(function (it) {
      var m = L.marker([it.lat, it.lon], { icon: pin(mode, false), title: it.name, keyboard: true });
      m.on("click", function (ev) { L.DomEvent.stopPropagation(ev); if (selMarker) selMarker.setIcon(pin(mode, false)); selMarker = m; m.setIcon(pin(mode, true)); peek(it); });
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
  window.ONAMAP = { map: map, setMode: setMode };
})();
