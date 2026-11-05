"""Hikes region (tightened Nov 5, 2026, approved by Cannon): southern Utah south of Payson, the Arizona strip
and northern edge, and the Nevada edge at Mesquite / Overton / Moapa.
- North edge 39.9 N: just south of Payson (40.04 N) and Santaquin (39.97 N); keeps Nephi, Manti, Price/Helper area south of 39.9.
- South edge 36.15 N: keeps Page, Lake Powell, the Arizona Strip, Kaibab/Navajo strip and the Grand Canyon North Rim (36.2 N);
  drops Tusayan / South Rim (36.0 N), Flagstaff (35.2 N), Sedona (34.9 N) and everything farther south.
- West -114.7 (Nevada edge), east -109.0 (Utah/Colorado line, keeps Moab, Monticello, Blanding).
- Nevada (west of -114.05): only up to 37.0 N (Mesquite, Overton, Moapa, Virgin Valley), not Great Basin or Pioche.
Previous box: 34.9 to 40.06 N.
"""
S, W, N, E = 36.15, -114.7, 39.9, -109.0
BBOX_STR = f"{W},{S},{E},{N}"


def inside(lat, lon):
    if not (S <= lat <= N and W <= lon <= E):
        return False
    if lon < -114.05 and lat > 37.0:
        return False
    return True
