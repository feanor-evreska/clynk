#!/usr/bin/env python3
"""Secret Beautanic · v5 abordable · textures 2D pour Blender (PIL).
Usage : python 01_textures.py <dossier_refs> <dossier_sortie>
Refs attendues (Dropbox design/3D/...) :
  masque-couvercle.png  (detail-logo-HD-09-12-2026/masque-medaillon-couvercle.png, monogramme festonné, blanc sur noir)
  patron-AO.png         (textures/client-artwork/AO-p2-patron-coffret-nettoye-x2.png, pour le logotype)
Sorties : etui_dessus_{col,mask}.png, etui_face_{col,mask}.png, leaflet.png, soie.png, etiquette.png
Échelle : 1 px = 0,1 mm (dessus 350 × 348 mm → 3500 × 3480 px réduit à 2048).
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps

REF, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

V567 = (0, 57, 44)        # Pantone 567 C #00392C
CREME = (251, 249, 223)   # Pantone 9064 C #FBF9DF
CLAIR = (49, 154, 130)    # #319A82 (à confirmer)
PX = 8                    # px par mm

medaillon = Image.open(REF / "masque-couvercle.png").convert("L")
patron = Image.open(REF / "patron-AO.png").convert("L")
# logotype : crop du patron AO (texte crème sur fond vert) → masque
logo = patron.crop((2880, 190, 3340, 320))
logo = ImageOps.autocontrast(logo).point(lambda v: 255 if v > 120 else 0)
logo = logo.crop(logo.getbbox())


def panneau(w_mm, h_mm):
    return Image.new("L", (int(w_mm * PX), int(h_mm * PX)), 0)


def coller(mask, src, cx_mm, cy_mm, larg_mm):
    s = src.resize((int(larg_mm * PX), int(larg_mm * PX * src.height / src.width)), Image.LANCZOS)
    mask.paste(255, (int(cx_mm * PX - s.width / 2), int(cy_mm * PX - s.height / 2)), s)


def sortir(mask, nom, fond=V567, encre=CREME, taille=None):
    mask = mask.filter(ImageFilter.GaussianBlur(0.6))
    col = Image.composite(Image.new("RGB", mask.size, encre), Image.new("RGB", mask.size, fond), mask)
    if taille:
        mask, col = mask.resize(taille, Image.LANCZOS), col.resize(taille, Image.LANCZOS)
    col.save(OUT / f"{nom}_col.png"); mask.save(OUT / f"{nom}_mask.png")


# 1. Dessus étui 350 (X) × 348 (Y) : filet de cadre crème + médaillon centré (Ø 86 mm)
m = panneau(350, 348)
d = ImageDraw.Draw(m)
ins = 24
d.rectangle([ins * PX, ins * PX, (350 - ins) * PX, (348 - ins) * PX], outline=255, width=int(1.0 * PX))
coller(m, medaillon, 175, 174, 86)
sortir(m, "etui_dessus", taille=(2048, 2036))

# 2. Face avant 350 × 148 : logotype centré, largeur 130 mm
m = panneau(350, 148)
coller(m, logo, 175, 74, 130)
sortir(m, "etui_face", taille=(2048, 866))

# 3. Leaflet A6 105 × 148 (couverture crème, médaillon + logotype en 567)
m = panneau(105, 148)
coller(m, medaillon, 52.5, 62, 52)
coller(m, logo, 52.5, 112, 50)
m = m.filter(ImageFilter.GaussianBlur(0.6))
Image.composite(Image.new("RGB", m.size, V567), Image.new("RGB", m.size, CREME), m).save(OUT / "leaflet.png")

# 4. Papier de soie : motif répété de monogrammes 567 sur fond crème (tuile 330 × 330)
m = panneau(330, 330)
pas = 55
for j in range(6):
    for i in range(6):
        coller(m, medaillon, pas / 2 + i * pas + (pas / 2 if j % 2 else 0) % pas, pas / 2 + j * pas, 26)
m = m.resize((1650, 1650), Image.LANCZOS)
Image.composite(Image.new("RGB", m.size, (120, 160, 145)), Image.new("RGB", m.size, (250, 249, 238)), m).save(OUT / "soie.png")

# 5. Étiquette bouteille (déroulée 303 × 110 mm) : crème + médaillon 567
m = panneau(303, 110)
coller(m, medaillon, 151.5, 50, 48)
m = m.filter(ImageFilter.GaussianBlur(0.6))
Image.composite(Image.new("RGB", m.size, V567), Image.new("RGB", m.size, CREME), m).save(OUT / "etiquette.png")
print("textures OK →", OUT)
