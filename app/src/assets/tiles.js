/* Base map: self-hosted Protomaps PMTiles (OpenStreetMap data, ODbL) from this site. Falls back to OSM demo tiles if the file is missing. */
window.onaBase = function (map) {
  "use strict";
  var ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · <a href="https://protomaps.com">Protomaps</a>';
  if (window.protomapsL && document.documentElement.dataset.tiles) {
    var lyr = protomapsL.leafletLayer({ url: document.documentElement.dataset.tiles, flavor: "light", lang: "en", maxDataZoom: 13, maxZoom: 17, attribution: ATTR });
    lyr.addTo(map);
    return "pmtiles";
  }
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 18, attribution: ATTR.split(" · ")[0] + " · demo tiles" }).addTo(map);
  return "osm-demo";
};
