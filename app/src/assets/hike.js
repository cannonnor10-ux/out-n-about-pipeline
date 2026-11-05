/* Hike page: load Leaflet only when the visitor asks for the interactive map or scrolls it into view. */
(function () {
  "use strict";
  var box = document.getElementById("hmap"), btn = document.getElementById("hmapbtn");
  if (!box) return;
  var D = JSON.parse(document.getElementById("ona-data").textContent), done = false;
  function css(h) { var l = document.createElement("link"); l.rel = "stylesheet"; l.href = h; document.head.appendChild(l); }
  function js(s, cb) { var e = document.createElement("script"); e.src = s; e.onload = cb; document.head.appendChild(e); }
  function go() {
    if (done) return; done = true;
    if (btn) btn.textContent = "Loading map…";
    css("/assets/vendor/leaflet/leaflet.css");
    js("/assets/vendor/leaflet/leaflet.js", function () { js("/assets/vendor/protomaps/protomaps-leaflet.js", function () { js("/assets/tiles.js", function () {
      box.innerHTML = "";
      var map = L.map(box, { zoomControl: true, scrollWheelZoom: false, attributionControl: true, maxZoom: 17 });
      window.onaBase(map);
      var line = L.polyline(D.g, { color: "#fff", weight: 8, opacity: 0.9 }).addTo(map);
      L.polyline(D.g, { color: "#b8461b", weight: 4 }).addTo(map);
      L.marker(D.th, { title: "Trailhead", keyboard: true, icon: L.divIcon({ className: "", iconSize: [34, 42], iconAnchor: [17, 40], html: '<div class="mpin" style="--c:#213a5c"><span>🥾</span></div>' }) }).addTo(map).bindPopup("Trailhead");
      map.fitBounds(line.getBounds().pad(0.15));
    }); }); });
  }
  if (btn) btn.addEventListener("click", go);
  if ("IntersectionObserver" in window && navigator.onLine) {
    var io = new IntersectionObserver(function (e) { if (e[0].isIntersecting) { setTimeout(go, 600); io.disconnect(); } }, { rootMargin: "100px" });
    io.observe(box);
  }
})();
