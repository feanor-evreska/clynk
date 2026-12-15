"""Secret Beautanic · Launch Kit · coffret v5 « abordable » · scène Blender (bpy 5.x, unités m).
Usage : python 02_scene.py <dossier_textures> <dossier_sortie> <vue> <plateau> <calage> [samples]
  vue     : 1 fermé 3/4 · 2 rabat ouvert, tiroir mi-sorti · 3 tiroir sorti, soie relevée · 4 détail vernis sélectif
  plateau : sauge | 567
  calage  : carton (P1, calage découpe 50 mm) | eva (P2, mousse EVA 50 mm, même découpe)
Cotes : packly/README.md + BRIEF-3D.md. Tout est en mm dans le code, converti en m (S).
Stade : exploration / présentation client, basse déf. Pas un fichier de prod.
"""
import sys, math, random
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
TEX, OUT, VUE, PLATEAU, CALAGE = Path(argv[0]), Path(argv[1]), int(argv[2]), argv[3], argv[4]
SAMPLES = int(argv[5]) if len(argv) > 5 else 48
OUT.mkdir(parents=True, exist_ok=True)
S = 0.001
random.seed(7)


def V(*a):
    return Vector(a) * S


def hexc(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


C567, CREME, SAUGE = "#00392C", "#FBF9DF", "#64A391"
KRAFT, KRAFT_F, BLANC_SBS = "#B8946A", "#7A5A3A", "#F1F0EA"

# ───────────────────────── scène ─────────────────────────
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "MILLIMETERS"


def col(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or sc.collection).children.link(c)
    return c


COL_ETUI = col("Étui SBS 400"); COL_PLAT = col("Plateau cannelure E")
COL_CAL = col("Rehausse + calage"); COL_CONT = col("Contenu"); COL_STUDIO = col("Studio")


def link(ob, c):
    for x in ob.users_collection:
        x.objects.unlink(ob)
    c.objects.link(ob)
    return ob


# ───────────────────────── matériaux ─────────────────────────
def nodes_principled(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    return m, nt, p


def img(nt, file, non_color=False):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(str(TEX / file), check_existing=True)
    if non_color:
        n.image.colorspace_settings.name = "Non-Color"
    return n


def mat_simple(name, color, rough=0.6, metal=0.0, coat=0.0):
    m, nt, p = nodes_principled(name)
    p.inputs["Base Color"].default_value = hexc(color) if isinstance(color, str) else color
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    if rough > 0.5: p.inputs["Specular IOR Level"].default_value = 0.3
    return m


def mat_imprime(name, tex_col, tex_mask=None, rough_mat=0.62, rough_vernis=0.12, relief=0.35):
    """Impression CMJN + vernis mat ; masque = vernis sélectif en relief (brillant + bump)."""
    m, nt, p = nodes_principled(name)
    c = img(nt, tex_col)
    nt.links.new(c.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough_mat
    p.inputs["Specular IOR Level"].default_value = 0.3
    if tex_mask:
        k = img(nt, tex_mask, True)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = rough_mat; mr.inputs["To Max"].default_value = rough_vernis
        nt.links.new(k.outputs["Color"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], p.inputs["Roughness"])
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = relief; b.inputs["Distance"].default_value = 0.00025
        nt.links.new(k.outputs["Color"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
        cw = nt.nodes.new("ShaderNodeMath"); cw.operation = "MULTIPLY"; cw.inputs[1].default_value = 0.6
        nt.links.new(k.outputs["Color"], cw.inputs[0]); nt.links.new(cw.outputs[0], p.inputs["Coat Weight"])
    return m


def mat_pli(name, color):
    """Pli rainé sur aplat : légère cassure blanche du SBS."""
    m, nt, p = nodes_principled(name)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 900.0; n.inputs["Detail"].default_value = 6
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.48; r.color_ramp.elements[0].color = hexc(color)
    r.color_ramp.elements[1].position = 0.62; r.color_ramp.elements[1].color = hexc("#C9CEC6")
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.7
    return m


def mat_tranche(name, axe_ep, ep_mm, liner_ext, liner_int, u_xy=False):
    """Tranche de cannelure E : 2 couches de papier + onde kraft (pas ≈ 3,4 mm), coordonnées objet."""
    m, nt, p = nodes_principled(name)
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sx.inputs[0])

    def math(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    u = math("ADD", sx.outputs["X"], sx.outputs["Y"]) if u_xy else sx.outputs["X"]
    v = math("ADD", math("DIVIDE", sx.outputs[axe_ep], ep_mm * S), 0.5)
    onde = math("ADD", math("MULTIPLY", math("SINE", math("MULTIPLY", u, 2 * math_pi / (3.4 * S))), 0.30), 0.5)
    ligne = math("LESS_THAN", math("ABSOLUTE", math("SUBTRACT", v, onde)), 0.08)
    ext = math("LESS_THAN", v, 0.14); inte = math("GREATER_THAN", v, 0.86)

    def mix(fac, a, b):
        n = N.new("ShaderNodeMix"); n.data_type = "RGBA"
        L.new(fac, n.inputs["Factor"])
        for i, c in ((6, a), (7, b)):
            if isinstance(c, str): n.inputs[i].default_value = hexc(c)
            else: L.new(c, n.inputs[i])
        return n.outputs[2]
    c = mix(ligne, KRAFT, KRAFT_F); c = mix(ext, c, liner_ext); c = mix(inte, c, liner_int)
    L.new(c, p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.9
    return m


math_pi = math.pi

M = {
    "dessus": mat_imprime("Mat – Étui dessus (CMJN + vernis mat + sélectif relief)", "etui_dessus_col.png", "etui_dessus_mask.png"),
    "face": mat_imprime("Mat – Étui face logotype", "etui_face_col.png", "etui_face_mask.png"),
    "567": mat_simple("Mat – SBS imprimé 567 vernis mat", C567, 0.62),
    "sbs": mat_simple("Mat – SBS blanc (intérieur / tranche)", BLANC_SBS, 0.8),
    "pli": mat_pli("Mat – Pli rainé 567", C567),
    "plateau": mat_simple("Mat – Plateau imprimé " + PLATEAU, SAUGE if PLATEAU == "sauge" else C567, 0.7),
    "creme": mat_simple("Mat – Calage crème imprimé", CREME, 0.75),
    "kraft": mat_simple("Mat – Kraft (dos cannelure)", KRAFT, 0.9),
    "eva": mat_simple("Mat – Mousse EVA vert foncé (hyp.)", "#0E3A2F", 0.55),
    "ruban": mat_simple("Mat – Ruban satin crème 25", CREME, 0.32, coat=0.2),
}
M["tranche_plateau"] = mat_tranche("Mat – Tranche cannelure plateau", "Y", 1.7,
                                   SAUGE if PLATEAU == "sauge" else C567, SAUGE if PLATEAU == "sauge" else C567)
M["tranche_calage"] = mat_tranche("Mat – Tranche cannelure calage", "Z", 1.7, KRAFT, CREME, u_xy=True)
M["tranche_rehausse"] = mat_tranche("Mat – Tranche cannelure rehausse", "Y", 1.7, BLANC_SBS, KRAFT)

# ───────────────────────── géométrie ─────────────────────────
FACES = ("+X", "-X", "+Y", "-Y", "+Z", "-Z")


def boite(name, dim, loc, coll, mats, rot=(0, 0, 0), uv_ref=None, parent=None):
    """Pavé dim (mm) centré sur loc (mm). mats : {'+Z': mat, ..., 'def': mat}. UV projetée par face."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * dim[0], v.co.y * dim[1], v.co.z * dim[2])) * S
    uv = bm.loops.layers.uv.new()
    ordre = []
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        key = ("+" if n[ax] > 0 else "-") + "XYZ"[ax]
        m = mats.get(key, mats["def"])
        if m not in ordre: ordre.append(m)
        f.material_index = ordre.index(m)
        a, b = [i for i in range(3) if i != ax]
        ref = uv_ref or dim
        for l in f.loops:
            u = l.vert.co[a] / S / ref[a] + 0.5; w = l.vert.co[b] / S / ref[b] + 0.5
            if key == "-X": u = 1 - u
            if key == "+Y": u = 1 - u
            l[uv].uv = (u, w)
    bm.to_mesh(me); bm.free()
    for m in ordre: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    if parent: ob.parent = parent
    ob.location = V(*loc); ob.rotation_euler = rot
    return ob


def arc(name, longueur, centre_yz, a0, R, t, mat, coll, x0=0.0, axe="X", parent=None, segs=8):
    """Quart de tube (pli) le long de X (ou Y), rayon ext. R, épaisseur t."""
    bm = bmesh.new(); rings = []
    for k in range(segs + 1):
        a = math.radians(a0 + 90 * k / segs)
        ring = []
        for r in (R, R - t):
            for x in (-longueur / 2, longueur / 2):
                p = (x + x0, centre_yz[0] + r * math.cos(a), centre_yz[1] + r * math.sin(a))
                if axe == "Y": p = (centre_yz[0] + r * math.cos(a), x + x0, centre_yz[1] + r * math.sin(a))
                ring.append(bm.verts.new(Vector(p) * S))
        rings.append(ring)
    for k in range(segs):
        A, B = rings[k], rings[k + 1]
        for (i, j) in ((0, 1), (3, 2)):
            bm.faces.new((A[i], A[j], B[j], B[i]))
        bm.faces.new((A[0], B[0], B[2], A[2])); bm.faces.new((A[1], A[3], B[3], B[1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    if parent: ob.parent = parent
    return ob


# ───────────────────────── 1. Étui SBS 400 ─────────────────────────
T = 0.485; R = 1.2
LX, LY, LZ = 350.0, 348.0, 148.0
ouvert = VUE in (2, 3)
etui = bpy.data.objects.new("Étui", None); COL_ETUI.objects.link(etui)
boite("Étui – dessus", (LX, LY - 2 * R, T), (0, 0, LZ - T / 2), COL_ETUI,
      {"+Z": M["dessus"], "-Z": M["sbs"], "def": M["sbs"]}, uv_ref=(LX, LY, T), parent=etui)
boite("Étui – fond", (LX, LY - 2 * R, T), (0, 0, T / 2), COL_ETUI, {"-Z": M["567"], "def": M["sbs"]}, parent=etui)
boite("Étui – face logotype", (LX, T, LZ - 2 * R), (0, -LY / 2 + T / 2, LZ / 2), COL_ETUI,
      {"-Y": M["face"], "def": M["sbs"]}, uv_ref=(LX, T, LZ), parent=etui)
boite("Étui – dos", (LX, T, LZ - 2 * R), (0, LY / 2 - T / 2, LZ / 2), COL_ETUI, {"+Y": M["567"], "def": M["sbs"]}, parent=etui)
for nom, c, a0 in (("avant-haut", (-LY / 2 + R, LZ - R), 90), ("arrière-haut", (LY / 2 - R, LZ - R), 0),
                   ("arrière-bas", (LY / 2 - R, R), 270), ("avant-bas", (-LY / 2 + R, R), 180)):
    arc("Étui – pli " + nom, LX, c, a0, R, T, M["pli"], COL_ETUI, parent=etui)


def bout(signe, ouvrir):
    """Bout à rabat rentrant. signe +1 : bout +X (rabat charnière en haut, côté tirette) ;
    -1 : bout -X (rabat charnière en bas, pattes opposées inversées)."""
    x = signe * LX / 2
    piv = bpy.data.objects.new(f"Rabat {'+' if signe > 0 else '-'}X – charnière", None); COL_ETUI.objects.link(piv)
    piv.parent = etui
    haut = signe > 0
    piv.location = V(x, 0, LZ if haut else 0)
    H = LZ - 1.0
    dz = -H / 2 if haut else H / 2
    boite("Rabat – panneau", (T, LY - 1.2, H), (signe * T / 2, 0, dz), COL_ETUI,
          {("+X" if signe > 0 else "-X"): M["567"], "def": M["sbs"]}, parent=piv)
    arc("Rabat – pli charnière", LY - 1.2, (0, 0), 0 if haut else 270, 0.9, T, M["pli"], COL_ETUI, axe="Y", parent=piv, segs=4) \
        .rotation_euler = (0, 0, 0)
    lang = bpy.data.objects.new("Rabat – languette (pivot)", None); COL_ETUI.objects.link(lang); lang.parent = piv
    lang.location = V(signe * T / 2, 0, -H if haut else H)
    boite("Rabat – languette rentrante", (16, LY - 4, T), (-signe * 8, 0, 0), COL_ETUI,
          {"def": M["sbs"], ("-Z" if haut else "+Z"): M["567"]}, parent=lang)
    for sy in (1, -1):
        pp = bpy.data.objects.new("Patte anti-poussière (pivot)", None); COL_ETUI.objects.link(pp); pp.parent = etui
        pp.location = V(x - signe * 0.6, sy * (LY / 2 - T), LZ / 2)
        f = boite("Patte anti-poussière", (55, T, LZ - 8), (signe * 27.5, -sy * T / 2, 0), COL_ETUI,
                  {("+Y" if sy > 0 else "-Y"): M["567"], "def": M["sbs"]}, parent=pp)
        me = f.data  # biseau de la patte
        for v in me.vertices:
            if v.co.x * signe > 20 * S:
                v.co.z *= 0.72
        pp.rotation_euler = (0, 0, math.radians(sy * signe * (18 if ouvrir else -90)))
    if ouvrir:
        a = math.radians(118 if VUE == 2 else 186)
        piv.rotation_euler = (0, -a * signe, 0)
        lang.rotation_euler = (0, math.radians(-40) * signe, 0)


bout(+1, ouvert); bout(-1, False)

# ───────────────────────── 2. Plateau + rehausse + calage + contenu (repère plateau) ─────────────────────────
PX_, PY_, PZ_, E = 343.0, 343.0, 144.0, 1.7
plateau = bpy.data.objects.new("Plateau (repère)", None); COL_PLAT.objects.link(plateau)
x_ferme = -LX / 2 + T + 0.6 + PX_ / 2           # poussé contre le bout -X, jeu tirette côté +X
plateau.location = V({1: x_ferme, 2: x_ferme + 175, 3: LX / 2 + 70 + PX_ / 2, 4: x_ferme}[VUE], 0, T + 0.4)
boite("Plateau – fond", (PX_, PY_, E), (0, 0, E / 2), COL_PLAT, {"def": M["plateau"]}, parent=plateau)
hp = PZ_ - E
for nom, loc, rot in (("avant", (0, -PY_ / 2 + E / 2), 0), ("arrière", (0, PY_ / 2 - E / 2), math.pi),
                      ("côté -X", (-PX_ / 2 + E / 2, 0), -math.pi / 2), ("côté +X tirette", (PX_ / 2 - E / 2, 0), math.pi / 2)):
    lg = PX_ if "côté" not in nom else PY_ - 2 * E
    boite("Plateau – paroi " + nom, (lg, E, hp), (*loc, E + hp / 2), COL_PLAT,
          {"+Z": M["tranche_plateau"], "def": M["plateau"]}, rot=(0, 0, rot), parent=plateau)

# tirette ruban 25 mm, boucle sur la paroi +X
def ruban(points_xz, larg=25.0, ep=0.35, nom="Tirette ruban crème 25 mm"):
    bm = bmesh.new(); prev = None
    for (x, z) in points_xz:
        a = bm.verts.new(V(x, -larg / 2, z)); b = bm.verts.new(V(x, larg / 2, z))
        if prev: bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free(); me.materials.append(M["ruban"])
    ob = bpy.data.objects.new(nom, me); COL_PLAT.objects.link(ob); ob.parent = plateau
    so = ob.modifiers.new("ép", "SOLIDIFY"); so.thickness = ep * S
    sub = ob.modifiers.new("lisse", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
    for p in me.polygons: p.use_smooth = True
    return ob


xw = PX_ / 2
if VUE == 1 or VUE == 4:
    ruban([(xw, 60), (xw + 1.2, 75), (xw + 2.4, 92), (xw + 1.2, 108), (xw, 120)])
else:
    ruban([(xw, 62), (xw + 14, 66), (xw + 34, 82), (xw + 42, 100), (xw + 30, 115), (xw + 10, 119), (xw, 120)])

# rehausse 335 × 335 × 36 int. (≈ 338 × 338 × 38 ext.)
ZR = E + 37.7; ZC = E + 89.4
RH = 338.0
boite("Rehausse – dessus", (RH, RH, E), (0, 0, ZR - E / 2), COL_CAL, {"+Z": M["kraft"], "def": M["kraft"]}, parent=plateau)
for nom, loc, rot, lg in (("a", (0, -RH / 2 + E / 2), 0, RH), ("b", (0, RH / 2 - E / 2), 0, RH),
                          ("c", (-RH / 2 + E / 2, 0), math.pi / 2, RH - 2 * E), ("d", (RH / 2 - E / 2, 0), math.pi / 2, RH - 2 * E)):
    boite("Rehausse – paroi " + nom, (lg, E, ZR - E - E), (*loc, E + (ZR - 2 * E) / 2), COL_CAL,
          {"def": M["sbs"]}, rot=(0, 0, rot), parent=plateau)

# découpe du calage (decoupe_calage.py : dessus 335, 3 trous, ponts 7,7)
COTE = 335.0


def rrect(cx, cy, w, h, r):
    return sbox(cx - w / 2 + r, cy - h / 2 + r, cx + w / 2 - r, cy + h / 2 - r).buffer(r, quad_segs=6)


# P1 carton : trou bouteille allongé 312 → 316 pour loger les coasters debout au pied de la bouteille (DXF à mettre à jour)
L_TROU_BT = 316.0 if CALAGE == "carton" else 312.0
trou_bt = rrect(-109.7, 0, 100.2, L_TROU_BT, 5)
trou_ds = unary_union([Point(-0.9, 0).buffer(51.0, quad_segs=24)] +
                      [rrect(-0.9, s * 51.0, 30.0, 30.0, 14.99) for s in (1, -1)])
trou_fl = rrect(108.8, 0, 102.0, 252.0, 5)
dessus = sbox(-COTE / 2, -COTE / 2, COTE / 2, COTE / 2).difference(unary_union([trou_bt, trou_ds, trou_fl]))
H_CAL = ZC - ZR  # ≈ 51,7


def plaque_trouee(name, poly, ep, z_centre, mats_top, mat_flanc, mat_bas):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"
    cu.extrude = ep / 2 * S
    for ring in [poly.exterior] + list(poly.interiors):
        pts = list(ring.coords)[:-1]
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x * S, y * S, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu); COL_CAL.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); cu_ = bpy.data.curves[name]; bpy.data.curves.remove(cu_)
    me.materials.append(mats_top); me.materials.append(mat_flanc); me.materials.append(mat_bas)
    for p in me.polygons:
        p.material_index = 0 if p.normal.z > 0.5 else (2 if p.normal.z < -0.5 else 1)
    o = bpy.data.objects.new(name, me); COL_CAL.objects.link(o); o.parent = plateau
    o.location = V(0, 0, z_centre)
    return o


if CALAGE == "carton":
    plaque_trouee("Calage – dessus découpé (cannelure E, crème)", dessus, E, ZC - E / 2,
                  M["creme"], M["tranche_calage"], M["kraft"])
    for nom, loc, rot, lg in (("a", (0, -COTE / 2 - E / 2), 0, COTE + 2 * E), ("b", (0, COTE / 2 + E / 2), 0, COTE + 2 * E),
                              ("c", (-COTE / 2 - E / 2, 0), math.pi / 2, COTE), ("d", (COTE / 2 + E / 2, 0), math.pi / 2, COTE)):
        boite("Calage – paroi " + nom, (lg, E, H_CAL), (*loc, ZR + H_CAL / 2), COL_CAL,
              {"+Z": M["tranche_rehausse"], "def": M["creme"]}, rot=(0, 0, rot), parent=plateau)
else:
    plaque_trouee("Calage – mousse EVA 50 mm découpée", sbox(-338 / 2, -338 / 2, 338 / 2, 338 / 2).difference(
        unary_union([trou_bt, trou_ds, trou_fl])), H_CAL, ZR + H_CAL / 2, M["eva"], M["eva"], M["eva"])

# ── contenu ──
def tour(name, profil, segs=64, mat=None, parent=plateau):
    """Révolution autour de +Z local ; profil [(z, r)] en mm."""
    bm = bmesh.new(); rings = []
    for (z, r) in profil:
        ring = [bm.verts.new(V(r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)]
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for k in range(segs):
            bm.faces.new((A[k], A[(k + 1) % segs], B[(k + 1) % segs], B[k]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); COL_CONT.objects.link(ob); ob.parent = parent
    return ob


# bouteille Ø 96,5 × 300, couchée (axe Y, col vers l'arrière)
verre, nt, p = nodes_principled("Mat – Verre extra-blanc légèrement teinté")
p.inputs["Base Color"].default_value = hexc("#E3EEE6"); p.inputs["Roughness"].default_value = 0.03
p.inputs["Transmission Weight"].default_value = 1.0; p.inputs["IOR"].default_value = 1.5
liquide = mat_simple("Mat – Liquide", "#E9DFAE", 0.05); liquide.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.9
r = 96.5 / 2
prof = [(0, 0.1), (0, 40), (1.5, 45.5), (5, r), (198, r), (215, r - 3), (232, 34), (248, 20), (258, 15.6), (284, 15.6),
        (286, 17.2), (300, 17.2), (300, 0.1)]
bt = bpy.data.objects.new("Bouteille (repère)", None); COL_CONT.objects.link(bt); bt.parent = plateau
Y_PIED = -L_TROU_BT / 2 + (12.5 if CALAGE == "carton" else 6)
bt.location = V(-109.7, Y_PIED, ZR + r); bt.rotation_euler = (-math.pi / 2, 0, 0)
tour("Bouteille – verre", prof, mat=verre, parent=bt)
tour("Bouteille – liquide", [(3, 0.1), (3, r - 3), (190, r - 3), (205, r - 6), (205, 0.1)], mat=liquide, parent=bt)
tour("Bouteille – capsule 567", [(244, 21.2), (258, 16.2), (284, 16.2), (286, 17.8), (300.6, 17.8), (300.6, 0.1)],
     mat=mat_simple("Mat – Capsule 567", C567, 0.35, 0.6), parent=bt)
et = mat_imprime("Mat – Étiquette bouteille", "etiquette.png")
lab = tour("Bouteille – étiquette", [(40, r + 0.25), (150, r + 0.25)], mat=et, parent=bt)
uvl = lab.data.uv_layers.new()
for poly in lab.data.polygons:
    for li in poly.loop_indices:
        co = lab.data.vertices[lab.data.loops[li].vertex_index].co
        a = (math.atan2(co.y, co.x) / (2 * math.pi)) % 1.0
        uvl.data[li].uv = (a, (co.z / S - 40) / 110)
lab.rotation_euler = (0, 0, math.radians(90))  # médaillon vers le haut

# dessous de bouteille Ø 100 (céramique 567 émaillée, hyp. épaisseur 12)
ds = tour("Dessous de bouteille Ø 100", [(0, 0.1), (0, 48), (1.5, 50), (12, 50), (12, 46), (10.5, 44), (10.5, 0.1)],
          mat=mat_simple("Mat – Céramique émaillée 567", C567, 0.12, coat=0.6))
ds.location = V(-0.9, 0, ZR + (12.5 if CALAGE == "eva" else 0))

# coasters liège Ø 80 × 3 (hyp. 4 pièces + film) : P1 debout au pied de la bouteille ; P2 à plat sous le dessous
liege = mat_simple("Mat – Liège", "#B98E5F", 0.85)
ln = liege.node_tree; lb = ln.nodes["Principled BSDF"]
nz = ln.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2500; nz.inputs["Detail"].default_value = 8
cr = ln.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = hexc("#8C6239"); cr.color_ramp.elements[1].color = hexc("#CFA676")
ln.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); ln.links.new(cr.outputs["Color"], lb.inputs["Base Color"])
for k in range(4):
    c_ = tour(f"Coaster liège Ø 80 – {k + 1}", [(0, 0.1), (0, 39.4), (0.3, 40), (2.7, 40), (3, 39.4), (3, 0.1)], mat=liege)
    if CALAGE == "carton":
        c_.location = V(-109.7, -L_TROU_BT / 2 + 0.3 + 3 * k, ZR + 40.2); c_.rotation_euler = (-math.pi / 2, 0, 0)
    else:
        c_.location = V(-0.9, 0, ZR + 3 * k)
if CALAGE == "eva":
    tour("EVA – réserve coasters Ø 82 (sous logement Ø 102)", [(0, 41), (0, 51), (12, 51), (12, 41), (0, 41)],
         mat=M["eva"]).location = V(-0.9, 0, ZR)

# coquelicot papier crépon (ivoire, cœur 567, tige sauge) : ~250 × 100, couché
fl = bpy.data.objects.new("Coquelicot (repère)", None); COL_CONT.objects.link(fl); fl.parent = plateau
fl.location = V(108.8, 0, ZR)
papier = mat_simple("Mat – Papier crépon ivoire", "#F3EBD6", 0.85)
pn = papier.node_tree; pb = pn.nodes["Principled BSDF"]
pb.inputs["Subsurface Weight"].default_value = 0.3
wav = pn.nodes.new("ShaderNodeTexWave"); wav.inputs["Scale"].default_value = 60; wav.inputs["Distortion"].default_value = 4
bump = pn.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
pn.links.new(wav.outputs["Fac"], bump.inputs["Height"]); pn.links.new(bump.outputs["Normal"], pb.inputs["Normal"])
for k in range(5):
    a = 2 * math.pi * k / 5 + 0.3
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
    pet = bpy.context.active_object; pet.name = f"Coquelicot – pétale {k + 1}"; link(pet, COL_CONT)
    pet.parent = fl
    pet.scale = V(27, 21, 6)
    pet.location = V(15 * math.cos(a), 78 + 15 * math.sin(a), 30 + 4 * math.sin(a * 2))
    pet.rotation_euler = (0.55 * math.cos(a) + 0.35, 0.55 * math.sin(a), a)
    d = pet.modifiers.new("froissé", "DISPLACE"); tx = bpy.data.textures.new(f"crepon{k}", "CLOUDS")
    tx.noise_scale = 0.35; d.texture = tx; d.strength = 0.25
    bpy.ops.object.shade_smooth(); pet.data.materials.append(papier)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1); c = bpy.context.active_object; link(c, COL_CONT)
c.name = "Coquelicot – cœur"; c.parent = fl; c.scale = V(11, 11, 8); c.location = V(0, 76, 34)
c.data.materials.append(mat_simple("Mat – Cœur 567", C567, 0.5)); bpy.ops.object.shade_smooth()
cu = bpy.data.curves.new("tige", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 2.6 * S; cu.bevel_resolution = 4
sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
for bp, co in zip(sp.bezier_points, [(0, 64, 30), (6, -10, 14), (-4, -118, 6)]):
    bp.co = V(*co); bp.handle_left_type = bp.handle_right_type = "AUTO"
tg = bpy.data.objects.new("Coquelicot – tige", cu); COL_CONT.objects.link(tg); tg.parent = fl
cu.materials.append(mat_simple("Mat – Tige papier sauge", "#4E7F68", 0.8))
for k, (y, rz) in enumerate(((10, 0.6), (-40, -0.7))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1); f_ = bpy.context.active_object; link(f_, COL_CONT)
    f_.name = f"Coquelicot – feuille {k + 1}"; f_.parent = fl
    f_.scale = V(9, 30, 1.6); f_.location = V(16 * (1 if k else -1), y, 9); f_.rotation_euler = (0, 0.25, rz)
    f_.data.materials.append(bpy.data.materials["Mat – Tige papier sauge"]); bpy.ops.object.shade_smooth()

# leaflet A6 posé sur le calage (sous la soie)
boite("Leaflet A6 105 × 148", (105, 148, 0.5), (-2, -78, ZC + 0.3), COL_CONT,
      {"+Z": mat_imprime("Mat – Leaflet couverture", "leaflet.png"), "def": M["creme"]}, rot=(0, 0, math.radians(-5)), parent=plateau)

# papier de soie imprimé 330 × 330
soie_m, nt, p = nodes_principled("Mat – Papier de soie imprimé")
t_ = img(nt, "soie.png"); nt.links.new(t_.outputs["Color"], p.inputs["Base Color"])
p.inputs["Roughness"].default_value = 0.8; p.inputs["Transmission Weight"].default_value = 0.35
p.inputs["Subsurface Weight"].default_value = 0.0
N_ = 96


def hauteur_contenu(x, y):
    h = None
    if Y_PIED < y < Y_PIED + 300 and abs(x + 109.7) < r:  # bouteille
        yy = y - Y_PIED; rr = r if yy < 198 else max(16.0, r - (yy - 198) * 0.33)
        if abs(x + 109.7) < rr:
            h = ZR + r + math.sqrt(max(0, rr * rr - (x + 109.7) ** 2))
    if 50 < x < 168 and 30 < y < 128:  # tête du coquelicot
        h = ZR + 58
    return h


def soie_posee():
    pts = {}
    for j in range(N_ + 1):
        for i in range(N_ + 1):
            x, y = -165 + 330 * i / N_, -165 + 330 * j / N_
            pts[i, j] = [x, y, ZC + 0.8 + (0.6 if -152 < y < -4 and -55 < x < 51 else 0)]
    dur = {k: hauteur_contenu(v[0], v[1]) for k, v in pts.items()}
    for it in range(40):
        new = {}
        for (i, j), v in pts.items():
            nb = [pts[a, b][2] for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if (a, b) in pts]
            z = 0.5 * v[2] + 0.5 * sum(nb) / len(nb)
            if dur[i, j]: z = max(z, dur[i, j] + 0.8)
            z = max(z, ZC + 0.6 - (6 if it > 30 else 0))
            new[i, j] = z
        for k in pts: pts[k][2] = new[k]
    for k, v in pts.items():
        v[2] += random.uniform(-0.4, 0.4)
        if k[0] in (0, N_) or k[1] in (0, N_): v[2] += 1.5
    return pts


def soie_relevee():
    """Soie relevée vers l'arrière : retombe à l'extérieur derrière le plateau, pli sur le bord."""
    yb = PY_ / 2
    path = [(yb - 70, ZC + 46), (yb - 40, PZ_ + 12), (yb - 8, PZ_ + 9), (yb + 1, PZ_ + 1), (yb + 4, PZ_ - 40),
            (yb + 9, 40), (yb + 22, 3), (yb + 60, 0.4), (yb + 400, 0.4)]
    dens = []
    for a, b in zip(path, path[1:]):
        L_ = math.dist(a, b)
        for k in range(int(L_ * 4)):
            t_ = k / (L_ * 4); dens.append((a[0] + (b[0] - a[0]) * t_, a[1] + (b[1] - a[1]) * t_))
    pts = {}
    for j in range(N_ + 1):
        s = 330 * j / N_
        yy, zz = dens[min(len(dens) - 1, int(s * 4))]
        for i in range(N_ + 1):
            x = -165 + 330 * i / N_
            pts[i, N_ - j] = [x + 3 * math.sin(s / 40), yy + 4 * math.sin(x / 35 + s / 50) * min(1, s / 60),
                               zz + random.uniform(-0.5, 0.5) + 3 * math.sin(x / 22) * (1 if s < 90 else 0.2)]
    return pts


pts = soie_relevee() if VUE == 3 else soie_posee()
bm = bmesh.new(); vv = {}; uvs = bm.loops.layers.uv.new()
for k, (x, y, z) in pts.items():
    vv[k] = bm.verts.new(V(x, y, z))
for j in range(N_):
    for i in range(N_):
        f = bm.faces.new((vv[i, j], vv[i + 1, j], vv[i + 1, j + 1], vv[i, j + 1]))
        for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
            l[uvs].uv = (a / N_, b / N_)
me = bpy.data.meshes.new("Papier de soie"); bm.to_mesh(me); bm.free()
for p_ in me.polygons: p_.use_smooth = True
me.materials.append(soie_m)
soie = bpy.data.objects.new("Papier de soie imprimé 330 × 330", me); COL_CONT.objects.link(soie); soie.parent = plateau
so = soie.modifiers.new("ép", "SOLIDIFY"); so.thickness = 0.08 * S

# ───────────────────────── studio + caméras ─────────────────────────
bpy.ops.mesh.primitive_plane_add(size=8); sol = bpy.context.active_object; sol.name = "Studio – sol"; link(sol, COL_STUDIO)
sol.data.materials.append(mat_simple("Mat – Studio gris clair", "#D6D6D2", 0.85))
w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = hexc("#CFCFCB"); w.node_tree.nodes["Background"].inputs[1].default_value = 0.18


def lampe(nom, loc, cible, energie, taille):
    L_ = bpy.data.lights.new(nom, "AREA"); L_.energy = energie; L_.size = taille
    o = bpy.data.objects.new(nom, L_); COL_STUDIO.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(cible) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


cam_d = bpy.data.cameras.new("Caméra"); cam = bpy.data.objects.new("Caméra", cam_d); COL_STUDIO.objects.link(cam)
sc.camera = cam


def viser(loc, cible, focale=50):
    cam.location = loc; cam_d.lens = focale
    cam.rotation_euler = (Vector(cible) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


if VUE == 4:
    viser((0.11, -0.30, 0.30), (0.0, -0.02, 0.148), 70)
    cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 0.33; cam_d.dof.aperture_fstop = 8
    lampe("Rasante gauche", (-0.7, -0.05, 0.175), (0, 0, 0.148), 45, 0.2)
    lampe("Reflet vernis (miroir caméra)", (-0.15, 0.36, 0.355), (0, -0.02, 0.148), 6, 0.12)
    lampe("Débouchage", (0.5, -0.5, 0.7), (0, 0, 0.1), 6, 1.0)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.03
    M["dessus"].node_tree.nodes["Bump"].inputs["Strength"].default_value = 0.8
    pb_ = M["dessus"].node_tree.nodes["Principled BSDF"]; pb_.inputs["Specular IOR Level"].default_value = 0.12
    M["dessus"].node_tree.nodes["Map Range"].inputs["To Min"].default_value = 0.78
else:
    lampe("Clé", (-0.9, -0.9, 1.3), (0.1, 0, 0), 85, 1.4)
    lampe("Remplissage", (1.2, -0.5, 0.6), (0.1, 0, 0.05), 22, 1.6)
    lampe("Contre", (0.2, 1.2, 1.0), (0.1, 0, 0.05), 45, 1.2)
    if VUE == 1:
        viser((0.52, -0.80, 0.56), (0.0, 0.0, 0.055), 50)
    elif VUE == 2:
        viser((0.70, -0.92, 0.70), (0.10, 0.0, 0.05), 46)
    else:
        viser((0.36, -0.66, 1.12), (0.23, 0.03, 0.04), 42)

# ───────────────────────── rendu ─────────────────────────
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 10; sc.cycles.transmission_bounces = 10
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"
nom = {1: "v1-ferme-3-4", 2: "v2-rabat-ouvert-tiroir-mi-sorti", 3: "v3-tiroir-sorti-contenu", 4: "v4-detail-vernis-selectif"}[VUE]
suffixe = "" if VUE in (1, 4) else f"-plateau-{PLATEAU}" + ("" if VUE == 2 else f"-{'P1-calage-carton' if CALAGE == 'carton' else 'P2-calage-EVA'}")
fichier = OUT / f"secret-beautanic-coffret-v5-abordable-{nom}{suffixe}-lowres-15-12-2026"
sc.render.filepath = str(fichier) + ".png"
bpy.ops.render.render(write_still=True)
if VUE == 3:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(fichier) + ".blend", compress=True)
print("RENDU", fichier)
