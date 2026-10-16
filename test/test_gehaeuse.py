"""Kollisionspruefung des Gehaeuses (Montage virtuell).
    python test/test_gehaeuse.py   (pip install manifold3d numpy)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "gehaeuse"))
import gehaeuse as g
from gehaeuse import box, cyl

PG7_NUT_D, PG7_NUT_H = 22.0, 5.0      # SW19, ueber Ecken ~22 mm
SMA_NUT_D, SMA_NUT_H = 9.5, 3.0       # SW8
PCB_T, PART_H = 1.6, 12.0             # Platine + Bauteile/Stiftleisten
TOL = 1e-3                            # mm^3

base, lid = g.base(), g.lid()
fails = 0

def hit(a, b):
    return (a ^ b).volume()

def check(name, vol):
    global fails
    ok = vol < TOL
    fails += not ok
    print(f"{'OK    ' if ok else 'FEHLER'} {name}: Ueberschneidung {vol:.2f} mm3")

nuts = [cyl(PG7_NUT_H, PG7_NUT_D).rotate((0, 90, 0))
        .translate((g.WALL, g.WALL + y, g.FLOOR + g.GLAND_Z)) for y in g.GLAND_Y]
if g.ANT_D > 0:
    nuts.append(cyl(SMA_NUT_H, SMA_NUT_D).rotate((0, 90, 0))
                .translate((g.OUT_L - g.WALL - SMA_NUT_H, g.WALL + g.ANT_Y, g.FLOOR + g.ANT_Z)))
boards = {n: box(l, w, PCB_T + PART_H, (g.WALL + x, g.WALL + y, g.FLOOR))
          for n, (l, w, x, y) in g.BOARDS.items()}

for i, n in enumerate(nuts):
    name = f"Mutter PG7 #{i + 1}" if i < len(g.GLAND_Y) else "Mutter SMA"
    check(f"{name} <-> Gehaeuse", hit(n, base))
    for j, m in enumerate(nuts[i + 1:], i + 1):
        check(f"{name} <-> Mutter #{j + 1}", hit(n, m))
    for bn, b in boards.items():
        check(f"{name} <-> {bn}", hit(n, b))

names = list(boards)
for i, bn in enumerate(names):
    check(f"{bn} <-> Gehaeuse (Taschen/Domes)", hit(boards[bn], base))
    for cn in names[i + 1:]:
        check(f"{bn} <-> {cn}", hit(boards[bn], boards[cn]))

# Deckel umdrehen und aufsetzen
mounted = lid.mirror((0, 0, 1)).translate((0, 0, g.BASE_H + g.LID_T))
check("Deckel <-> Unterteil", hit(mounted, base))
bb = mounted.bounding_box()
gap = g.BASE_H - g.LIP_H - (g.FLOOR + max(PCB_T + PART_H, g.RIB_H))
print(f"{'OK    ' if gap > 0 else 'FEHLER'} Deckelrand ueber Platinen: {gap:.1f} mm Luft")
fails += gap <= 0
# Schraubloecher fluchten mit den Domes
for bx, by in g.boss_xy():
    probe = cyl(g.LID_T + 2, 1.0, (bx, by, g.BASE_H - 1))
    if hit(probe, mounted) > TOL:
        print(f"FEHLER Schraubloch bei ({bx:.1f}, {by:.1f}) verdeckt"); fails += 1
print(f"{fails} FEHLER" if fails else "Gehaeuse OK")
sys.exit(fails != 0)
