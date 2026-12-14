#!/usr/bin/env python3
"""Secret Beautanic · variante Packly · fichier de découpe du calage (dessus 335 × 335 mm).
Plateau cannelure E 340 × 340 × 142 int. · rehausse 335 × 335 × 36 · calage 335 × 335 × 50 · étui SBS 400 347 × 147 × 349.
Bouteille = enveloppe max (Ø 98,2 × 310) : contour à affiner avec le plan client.
Sorties : decoupe_calage_335.svg / .dxf (mm, 1:1). Trait de coupe uniquement.
"""
from pathlib import Path
from build123d import (BuildSketch, Rectangle, RectangleRounded, Circle, Locations, Mode,
                       ExportDXF, ExportSVG, LineType, Unit)

ICI = Path(__file__).resolve().parent
COTE = 335.0          # dessus du calage (int. Packly)
JEU = 1.0             # jeu par côté dans les trous
BT_D, BT_L = 98.2, 310.0
FL_L, FL_l = 250.0, 100.0
DS_D = 100.0
ENC_L, ENC_P = 30.0, 15.0   # encoche doigt : largeur, profondeur

larg = {"bouteille": BT_D + 2 * JEU, "dessous": DS_D + 2 * JEU, "fleur": FL_l + 2 * JEU}
pont = (COTE - sum(larg.values())) / 4
x = -COTE / 2 + pont
cx = {}
for k in ("bouteille", "dessous", "fleur"):
    cx[k] = x + larg[k] / 2
    x += larg[k] + pont

with BuildSketch() as sk:
    Rectangle(COTE, COTE)
    with Locations((cx["bouteille"], 0)):
        RectangleRounded(larg["bouteille"], BT_L + 2 * JEU, 5, mode=Mode.SUBTRACT)
    with Locations((cx["fleur"], 0)):
        RectangleRounded(larg["fleur"], FL_L + 2 * JEU, 5, mode=Mode.SUBTRACT)
    with Locations((cx["dessous"], 0)):
        Circle(larg["dessous"] / 2, mode=Mode.SUBTRACT)
    # encoches doigts du dessous de bouteille, devant et derrière (axe Y)
    with Locations((cx["dessous"], larg["dessous"] / 2), (cx["dessous"], -larg["dessous"] / 2)):
        RectangleRounded(ENC_L, 2 * ENC_P, ENC_L / 2 - 0.01, mode=Mode.SUBTRACT)

face = sk.sketch
dxf = ExportDXF(unit=Unit.MM); dxf.add_layer("COUPE"); dxf.add_shape(face, layer="COUPE")
dxf.write(str(ICI / "decoupe_calage_335.dxf"))
svg = ExportSVG(unit=Unit.MM, margin=10); svg.add_layer("COUPE", line_color=(255, 0, 0), line_weight=0.25)
svg.add_shape(face, layer="COUPE"); svg.write(str(ICI / "decoupe_calage_335.svg"))
print(f"ponts entre trous : {pont:.1f} mm")
for k, v in cx.items():
    print(f"{k:10s} centre X {v:+.1f} mm · largeur trou {larg[k]:.1f} mm")
