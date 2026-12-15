"""Secret Beautanic · Launch Kit · coffret v5 « abordable » · scène Blender (bpy 5.x, unités m).
Usage : python 02_scene.py <dossier_textures> <dossier_sortie> <vue> <plateau> <calage> [samples]
  vue     : 1 fermé 3/4 · 2 rabat ouvert, tiroir mi-sorti · 3 tiroir sorti, soie relevée · 4 détail vernis sélectif
            · 5 dessus orthographique du tiroir (contrôle des jeux, sans soie) · 6 gros plan encoches + passants
            · 7 tiroir sorti, soie posée sur le contenu · 8 gros plan fleur (sans soie) · 9 gros plan dessous de bouteille
  env SB_COASTERS=sousbock : 4 coasters carton sous-bock 1,2 festonnés imprimés recto verso
  env SB_DESSOUS=liege : dessous de bouteille liège rond Ø 100 découpé laser (gravure cercle + médaillon « sb ») à la place de la céramique
  env SB_FLEUR=bleuet [SB_FLEUR_COUL=bleu|blanc] : brin de bleuet artificiel 3 têtes à la place de la fleur ivoire
  plateau : sauge | 567
  calage  : carton (P1, calage découpe 50 mm) | eva (P2, mousse EVA 50 mm, même découpe)
Cotes : packly/README.md + BRIEF-3D.md. Tout est en mm dans le code, converti en m (S).
Stade : exploration / présentation client, basse déf. Pas un fichier de prod.
Contenu (fleur ivoire et or + carte à 2 passants, bouteille d'après plan, soie motif B) repris de la scène de référence :
  SB_SOURCE_BLEND=<…/Coffrets-ABC-ouverts-et-fermes.blend>  (1 unité = 1 m)
"""
import sys, os, math, random
from pathlib import Path
import bpy, bmesh
sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I retire le dossier du script
from mathutils import Vector, Matrix, Euler
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
TEX, OUT, VUE, PLATEAU, CALAGE = Path(argv[0]), Path(argv[1]), int(argv[2]), argv[3], argv[4]
SAMPLES = int(argv[5]) if len(argv) > 5 else 48
HD = os.environ.get("SB_HD") == "1"  # haute déf : 2560 × 1440, soie plus fine
DESSOUS = os.environ.get("SB_DESSOUS", "ceramique")  # ceramique | liege (dessous de bouteille liège découpé laser, festonné)
EP_DS = 12.0 if DESSOUS == "ceramique" else 6.0  # épaisseur du dessous de bouteille (hyp.)
COASTERS = os.environ.get("SB_COASTERS", "liege")  # liege (Ø 80 × 3) | sousbock (carton sous-bock 1,2 festonné, imprimé R/V)
EP_CO = 3.0 if COASTERS == "liege" else 1.2
FLEUR = os.environ.get("SB_FLEUR", "ivoire")  # ivoire (scène de référence) | bleuet (fleur artificielle 3 têtes)
FLEUR_COUL = os.environ.get("SB_FLEUR_COUL", "bleu")  # bleuet : bleu | blanc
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
    "eva": mat_simple("Mat – Mousse EVA noire (teinte standard)", "#141615", 0.6),
    "feuille": mat_simple("Mat – Feuille imprimée verte sur EVA (hyp.)", "#0E3A2F", 0.72),
    "fente": mat_simple("Mat – Fente (ombre)", "#1B1A17", 0.9),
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
plateau.location = V({1: x_ferme, 2: x_ferme + 175, 3: LX / 2 + 70 + PX_ / 2, 7: LX / 2 + 70 + PX_ / 2, 5: LX / 2 + 70 + PX_ / 2, 6: LX / 2 + 70 + PX_ / 2, 8: LX / 2 + 70 + PX_ / 2, 9: LX / 2 + 70 + PX_ / 2, 10: x_ferme, 4: x_ferme}[VUE], 0, T + 0.4)
boite("Plateau – fond", (PX_, PY_, E), (0, 0, E / 2), COL_PLAT, {"def": M["plateau"]}, parent=plateau)
hp = PZ_ - E
for nom, loc, rot in (("avant", (0, -PY_ / 2 + E / 2), 0), ("arrière", (0, PY_ / 2 - E / 2), math.pi),
                      ("côté -X", (-PX_ / 2 + E / 2, 0), -math.pi / 2), ("côté +X tirette", (PX_ / 2 - E / 2, 0), math.pi / 2)):
    lg = PX_ if "côté" not in nom else PY_ - 2 * E
    boite("Plateau – paroi " + nom, (lg, E, hp), (*loc, E + hp / 2), COL_PLAT,
          {"+Z": M["tranche_plateau"], "def": M["plateau"]}, rot=(0, 0, rot), parent=plateau)

# tirette ruban 25 mm, boucle sur la paroi +X
def mat_satin(nom, coul):
    """Satin crème : brillance anisotrope dans le sens du ruban, fils de chaîne en léger relief, lisières plus mates."""
    m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = hexc(coul); p.inputs["Roughness"].default_value = 0.3
    p.inputs["Anisotropic"].default_value = 0.75; p.inputs["Specular IOR Level"].default_value = 0.45
    p.inputs["Sheen Weight"].default_value = 0.35; p.inputs["Sheen Roughness"].default_value = 0.4
    p.inputs["Subsurface Weight"].default_value = 0.08
    tg = nt.nodes.new("ShaderNodeTangent"); tg.direction_type = "UV_MAP"; nt.links.new(tg.outputs["Tangent"], p.inputs["Tangent"])
    uv = nt.nodes.new("ShaderNodeUVMap"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs["UV"], sp.inputs[0])
    cb = nt.nodes.new("ShaderNodeCombineXYZ")
    mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 3.0
    mv = nt.nodes.new("ShaderNodeMath"); mv.operation = "MULTIPLY"; mv.inputs[1].default_value = 260.0  # ≈ 0,1 mm entre fils
    nt.links.new(sp.outputs["X"], mu.inputs[0]); nt.links.new(sp.outputs["Y"], mv.inputs[0])
    nt.links.new(mu.outputs[0], cb.inputs["X"]); nt.links.new(mv.outputs[0], cb.inputs["Y"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 2.0
    nt.links.new(cb.outputs[0], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.00005
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    return m


M["ruban"] = mat_satin("Mat – Ruban satin crème 25 (anisotrope)", CREME)


def ruban(points_xz, larg=25.0, ep=0.3, nom="Tirette ruban crème 25 mm", x_libre=None):
    """Ruban 25 mm : chemin densifié (Catmull-Rom), section légèrement bombée et petite torsion sur la partie libre
    (x > x_libre), à plat là où il est collé. UV : u le long du ruban, v en travers (pour l'anisotropie)."""
    P = [Vector((x, 0, z)) for x, z in points_xz]
    C = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        n = max(2, int((p2 - p1).length / 1.2))
        for k in range(n):
            t = k / n
            C.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    C.append(P[-1])
    libre = [x_libre is not None and c.x > x_libre for c in C]
    L = [0.0]
    for a, b in zip(C, C[1:]): L.append(L[-1] + (b - a).length)
    il = [i for i, f in enumerate(libre) if f]
    l0, l1 = (L[il[0]], L[il[-1]]) if il else (0, 1)
    NV = 9; bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); rows = []
    for i, c in enumerate(C):
        t = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized()
        nrm = Vector((-t.z, 0, t.x))
        u_ = (L[i] - l0) / max(1e-6, l1 - l0) if libre[i] else 0.0
        f = math.sin(math.pi * u_) if libre[i] else 0.0
        th = 0.13 * f * math.sin(2.1 * math.pi * u_ + 0.4)  # torsion ≈ ±7°
        wv = Vector((0, 1, 0)) * math.cos(th) + nrm * math.sin(th)
        row = []
        for k in range(NV):
            v = -1 + 2 * k / (NV - 1)
            cup = 0.45 * f * (1 - v * v)  # bombé de la section sur la boucle
            pt = c + wv * (v * larg / 2) + nrm * cup + Vector((0, 1.2 * f * math.sin(math.pi * u_ * 1.3), 0))
            row.append(bm.verts.new(pt * S))
        rows.append(row)
    for i in range(len(rows) - 1):
        for k in range(NV - 1):
            fa = bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))
            for lp, (a, b) in zip(fa.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))):
                lp[uvl].uv = (L[a] / larg, b / (NV - 1))
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free(); me.materials.append(M["ruban"])
    ob = bpy.data.objects.new(nom, me); COL_PLAT.objects.link(ob); ob.parent = plateau
    so = ob.modifiers.new("ép", "SOLIDIFY"); so.thickness = ep * S; so.offset = 0
    bv = ob.modifiers.new("chanfrein", "BEVEL"); bv.width = 0.08 * S; bv.segments = 2
    for p in me.polygons: p.use_smooth = True
    return ob


# tirette (croquis Clément, rév. 5) : pas de fente. Ruban 25 mm collé à plat sur la face intérieure de la paroi +X,
# il passe par-dessus le chant supérieur et retombe en boucle à l'extérieur ; retour par-dessus le chant et collé
# à l'intérieur (2 épaisseurs de 0,3 mm sur le chant). Tiroir fermé : boucle rabattue à plat contre la paroi.
xw = PX_ / 2; xin = xw - E; Zt = PZ_
dedans_a = [(xin - 0.2, Zt - 30), (xin - 0.2, Zt - 1.5), (xin + 0.2, Zt + 0.22), (xw - 0.3, Zt + 0.22), (xw + 0.2, Zt - 1.0)]
dedans_b = [(xw + 0.65, Zt - 1.0), (xw + 0.2, Zt + 0.6), (xin + 0.2, Zt + 0.6), (xin - 0.55, Zt - 1.5), (xin - 0.55, Zt - 27)]
if VUE == 1 or VUE == 4:
    boucle = [(xw + 0.2, Zt - 12), (xw + 0.3, Zt - 32), (xw + 0.6, Zt - 50), (xw + 1.3, Zt - 55), (xw + 1.0, Zt - 49),
              (xw + 0.8, Zt - 28), (xw + 0.65, Zt - 6)]
else:
    boucle = [(xw + 0.3, Zt - 12), (xw + 1.8, Zt - 26), (xw + 5.5, Zt - 40), (xw + 12, Zt - 52), (xw + 20, Zt - 57),
              (xw + 26, Zt - 50), (xw + 25, Zt - 36), (xw + 17, Zt - 20), (xw + 7, Zt - 9), (xw + 1.8, Zt - 3.2)]
ruban(dedans_a + boucle + dedans_b, ep=0.3, x_libre=xw + 0.7)

# rehausse 335 × 335 × 36 int. (≈ 338 × 338 × 38 ext.)
# calage du haut ramené à mi-bouteille au maximum : dessus à 48 mm au-dessus du fond (axe bouteille ≈ 48,9)
ZR = E + 37.7; ZC = ZR + 48.0
KIT = os.environ.get("SB_KIT")  # mode kit : calage + contenu seuls, pour les coffrets premium
RH = float(os.environ.get("SB_KIT_COTE", "338"))  # côté extérieur du fond (rehausse)
for nom, loc, rot, lg in (("a", (0, -RH / 2 + E / 2), 0, RH), ("b", (0, RH / 2 - E / 2), 0, RH),
                          ("c", (-RH / 2 + E / 2, 0), math.pi / 2, RH - 2 * E), ("d", (RH / 2 - E / 2, 0), math.pi / 2, RH - 2 * E)):
    boite("Rehausse – paroi " + nom, (lg, E, ZR - E - E), (*loc, E + (ZR - 2 * E) / 2), COL_CAL,
          {"def": M["sbs"]}, rot=(0, 0, rot), parent=plateau)

# découpe du calage (decoupe_calage.py : dessus 335, 3 trous, ponts 7,7)
COTE = RH - 3.0


def rrect(cx, cy, w, h, r):
    return sbox(cx - w / 2 + r, cy - h / 2 + r, cx + w / 2 - r, cy + h / 2 - r).buffer(r, quad_segs=6)


# ── contenu repris de la scène de référence (fleur + bouteille + matière soie) ──
SRC = os.environ.get("SB_SOURCE_BLEND")
assert SRC and Path(SRC).exists(), "SB_SOURCE_BLEND : chemin de la scène de référence"
C_FLEUR, C_BT = "Fleur ivoire et or · carte à deux passants", "Bouteille Ø96.5×300"
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.collections = [n for n in src.collections if n in (C_FLEUR, C_BT)]
    dst.materials = [n for n in src.materials if n == "Soie option B"]
for c_ in (C_FLEUR, C_BT):
    COL_CONT.children.link(bpy.data.collections[c_])
BT_OBJS = list(bpy.data.collections[C_BT].all_objects)
SRC_BASE = Vector((-0.150, -0.109, 0.0662))  # pied de bouteille, axe +X, étiquette vers +Z (scène source)
st_ = {}
for o in BT_OBJS:
    R3 = o.matrix_basis.to_3x3()
    for v in o.data.vertices:
        w_ = o.matrix_basis @ v.co - SRC_BASE  # objets source sans parent ; matrix_world pas encore évaluée
        n_ = R3 @ v.normal; rr = math.hypot(w_.y, w_.z)
        if rr < 1e-6 or (n_.y * w_.y + n_.z * w_.z) / rr < 0.3:  # surface extérieure seulement (normale vers l'extérieur)
            continue
        t = round(w_.x / S, 1)
        st_[t] = max(st_.get(t, 0), rr / S)
_st = sorted(st_.items())  # on écarte les points dominés (piqûre du fond, faces internes)
st_ = dict((t, r_) for t, r_ in _st if r_ >= 0.7 * max(r2 for t2, r2 in _st if abs(t2 - t) <= 25))
STA = sorted(st_.items())  # stations (position axiale mm, rayon max mm)
R_BT = max(r_ for _, r_ in STA)
L_BT = STA[-1][0] - STA[0][0]


def r_bt(t):
    """Rayon extérieur de la bouteille à t mm du pied (interpolé entre stations)."""
    if t < STA[0][0] or t > STA[-1][0]:
        return None
    for (t0, r0), (t1, r1) in zip(STA, STA[1:]):
        if t0 <= t <= t1:
            return max(r0, r1) if t1 - t0 < 0.05 else r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return STA[-1][1]


Y_PIED = -150.0  # bouteille centrée dans le calage, col/capsule vers l'arrière
X_BT = -109.7
# trou bouteille en pans droits : enveloppe réelle + 1 mm de jeu, simplifiée
cote_g = [(X_BT - r_bt(t) - 1, Y_PIED + t) for t in [STA[0][0] + k * 2.0 for k in range(int(L_BT / 2) + 1)] + [STA[-1][0]]]
cote_g = [(cote_g[0][0], Y_PIED + STA[0][0] - 1)] + cote_g + [(cote_g[-1][0], Y_PIED + STA[-1][0] + 1)]
env = Polygon(cote_g + [(2 * X_BT - x, y) for x, y in reversed(cote_g)]).buffer(0)
# découpe simple : profil réduit à quelques pans droits qui enveloppent toujours la bouteille (+1 mm)
prof_ = [(t, r_bt(t)) for t in [STA[0][0] + k * 1.0 for k in range(int(L_BT) + 1)]]


def pans(pts, tol=3.0):
    """Douglas-Peucker sur le profil, puis chaque pan est décalé vers l'extérieur pour couvrir le profil."""
    from shapely.geometry import LineString
    sim = list(LineString(pts).simplify(tol).coords)
    out = []
    for (t0, r0), (t1, r1) in zip(sim, sim[1:]):
        d = max(r - (r0 + (r1 - r0) * (t - t0) / (t1 - t0)) for t, r in pts if t0 <= t <= t1)
        out.append(((t0, r0 + max(d, 0)), (t1, r1 + max(d, 0))))
    res = [out[0][0]]
    for (a0, a1), (b0, b1) in zip(out, out[1:]):  # sommet commun : le plus large des deux pans
        res.append((a1[0], max(a1[1], b0[1])))
    res.append(out[-1][1])
    return res


PANS = pans(prof_)
cote_g = [(X_BT - (r + 1), Y_PIED + t) for t, r in PANS]
cote_g = [(cote_g[0][0], Y_PIED + STA[0][0] - 1)] + cote_g[1:-1] + [(cote_g[-1][0], Y_PIED + STA[-1][0] + 1)]
trou_bt = Polygon(cote_g + [(2 * X_BT - x, y) for x, y in reversed(cote_g)]).buffer(0)
print("DÉCOUPE BOUTEILLE", len(trou_bt.exterior.coords) - 1, "sommets", [(round(t), round(r_, 1)) for t, r_ in PANS])
trou_ds = unary_union([Point(-0.9, 0).buffer(51.0, quad_segs=24)] +
                      [rrect(-0.9, s * 51.0, 30.0, 30.0, 14.99) for s in (1, -1)])
# réserve fleur rectangulaire autour de la carte 83,5 × 242 (pétales débordants)
X_FL = 108.8
trou_fl = rrect(X_FL, 0, 94.0, 250.0, 1.0)
# Dessous céramique Ø 100 × 12 et 4 coasters liège Ø 80 × 3 debout, perpendiculaires au calage (P1 et P2).
# Encoche pleine largeur dans le calage du haut + encoche plus courte (corde) dans le dessus de la rehausse :
# le disque descend de ENF mm dans la rehausse et repose sur les extrémités de l'encoche basse.
ENF = 15.0
Y_DS, Y_ENC = 30.0, (60.0, 70.0, 80.0, 90.0)
corde = lambda R: 2 * math.sqrt(R * R - (R - ENF) ** 2)
# livret A6 105 × 148 posé à plat sur le calage ; P1 : pincé par 2 fentes en arc de cercle aux coins avant
LV_X, LV_Y, LV_W, LV_H, R_ARC = 0.0, -85.0, 105.0, 148.0, 22.0
coins_lv = [(LV_X + sx * LV_W / 2, LV_Y - LV_H / 2) for sx in (-1, 1)]
rect_lv = sbox(LV_X - LV_W / 2 - 2.5, LV_Y - LV_H / 2 - 2.5, LV_X + LV_W / 2 + 2.5, LV_Y + LV_H / 2 + 2.5)
fentes_lv = [Point(c).buffer(R_ARC + 0.4, quad_segs=24).difference(Point(c).buffer(R_ARC - 0.4, quad_segs=24)).intersection(rect_lv)
             for c in coins_lv]
trous = [trou_bt, rrect(-0.9, Y_DS, 102.0, EP_DS + 1.5, 1.0)] + [rrect(-0.9, yc, 82.0, EP_CO + 0.8, 0.5) for yc in Y_ENC]
if CALAGE == "carton":  # encoches plus courtes dans le fond : le disque descend de ENF mm et repose sur leurs extrémités
    trous_bas = [rrect(-0.9, Y_DS, corde(50) + 1, EP_DS + 1.5, 1.0)] + [rrect(-0.9, yc, corde(40) + 1, EP_CO + 0.8, 0.5) for yc in Y_ENC]
    Z_DISQ = ZR - ENF
else:  # P2 : encoches traversantes dans la mousse, disques posés sur le fond
    trous_bas = []
    Z_DISQ = ZR
trous = trous + fentes_lv if CALAGE == "carton" else trous
dessus = sbox(-COTE / 2, -COTE / 2, COTE / 2, COTE / 2).difference(unary_union(trous))
H_CAL = ZC - ZR  # 48


def plaque_trouee(name, poly, ep, z_centre, mats_top, mat_flanc, mat_bas):
    """Plaque découpée : triangulation contrainte du polygone à trous (shapely), extrudée sur ep."""
    import shapely
    bm = bmesh.new(); cache = {}

    def vt(x, y, z):
        k = (round(x, 4), round(y, 4), z)
        if k not in cache:
            cache[k] = bm.verts.new(V(x, y, z))
        return cache[k]
    for tri in shapely.constrained_delaunay_triangles(poly).geoms:
        c3 = list(tri.exterior.coords)[:3]
        if Polygon(c3).area < 1e-6:
            continue
        if Polygon(c3).exterior.is_ccw is False:
            c3 = c3[::-1]
        bm.faces.new([vt(x, y, ep / 2) for x, y in c3])
        bm.faces.new([vt(x, y, -ep / 2) for x, y in reversed(c3)])
    for ring in [poly.exterior] + list(poly.interiors):
        pts = list(ring.coords)[:-1]
        if ring.is_ccw != (ring is poly.exterior):
            pts = pts[::-1]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            bm.faces.new((vt(x0, y0, -ep / 2), vt(x1, y1, -ep / 2), vt(x1, y1, ep / 2), vt(x0, y0, ep / 2)))
    for f in bm.faces:  # faces haut/bas orientées et matériau par position (pas par normale)
        zs = [v.co.z for v in f.verts]
        if max(zs) - min(zs) < 1e-9:
            haut = zs[0] > 0
            f.normal_update()
            if (f.normal.z > 0) != haut:
                f.normal_flip()
            f.material_index = 0 if haut else 2
        else:
            f.material_index = 1
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mats_top); me.materials.append(mat_flanc); me.materials.append(mat_bas)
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
    plaque_trouee("Calage – mousse EVA 50 mm découpée", sbox(-RH / 2, -RH / 2, RH / 2, RH / 2).difference(
        unary_union(trous)), H_CAL, ZR + H_CAL / 2, M["eva"], M["eva"], M["eva"])
    # feuille imprimée verte posée sur la mousse : mêmes découpes + fentes livret
    plaque_trouee("Calage – feuille imprimée verte 0,5 mm", sbox(-RH / 2, -RH / 2, RH / 2, RH / 2).difference(
        unary_union(trous + fentes_lv)), 0.5, ZC + 0.25, M["feuille"], M["sbs"], M["sbs"])
    ZC += 0.5  # dessus utile = dessus de la feuille
if True:  # languettes entre fente et coin : le coin du livret passe dessous
    for k, c in enumerate(coins_lv):
        lg_ = Point(c).buffer(R_ARC - 0.4, quad_segs=24).intersection(sbox(LV_X - LV_W / 2, LV_Y - LV_H / 2, LV_X + LV_W / 2, LV_Y + LV_H / 2))
        plaque_trouee(f"Calage – languette livret {k + 1}", lg_, 0.5, ZC + 0.85, M["creme"] if CALAGE == "carton" else M["feuille"],
                      M["tranche_calage"] if CALAGE == "carton" else M["sbs"], M["kraft"] if CALAGE == "carton" else M["sbs"])
# fond (dessus de rehausse) : carton imprimé crème, P1 et P2
plaque_trouee("Rehausse – dessus imprimé crème", sbox(-RH / 2, -RH / 2, RH / 2, RH / 2).difference(unary_union(trous_bas))
              if trous_bas else sbox(-RH / 2, -RH / 2, RH / 2, RH / 2), E, ZR - E / 2, M["creme"], M["tranche_calage"], M["kraft"])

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


# bouteille d'après plan (scène de référence), couchée, étiquette vers le haut, capsule vers l'arrière
r = R_BT
bt = bpy.data.objects.new("Bouteille (repère)", None); COL_CONT.objects.link(bt); bt.parent = plateau
bt.matrix_basis = (Matrix.Translation(V(X_BT, Y_PIED, ZR + R_BT + 0.3)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
                   @ Matrix.Translation(-SRC_BASE))
for o in BT_OBJS:
    o.parent = bt; o.matrix_parent_inverse = Matrix.Identity(4)

# dessous de bouteille Ø 100 (céramique 567 émaillée, hyp. épaisseur 12)
def mat_liege(name, c0, c1, grain=2500):
    """Liège aggloméré : granulés (voronoï) + bruit fin, mat."""
    m, nt, p = nodes_principled(name); p.inputs["Roughness"].default_value = 0.88; p.inputs["Specular IOR Level"].default_value = 0.2
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = grain / 3  # granulés ≈ 1 mm, teinte aléatoire
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = grain; nz.inputs["Detail"].default_value = 8
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], sp.inputs[0])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = 0.65
    nt.links.new(sp.outputs[0], mx.inputs[0]); nt.links.new(nz.outputs["Fac"], mx.inputs[2])
    mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = 0.7
    nt.links.new(mx.outputs[0], mm.inputs[0]); mx = mm
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = hexc(c0); cr.color_ramp.elements[1].color = hexc(c1)
    cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[1].position = 0.72
    nt.links.new(mx.outputs[0], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.0003
    nt.links.new(mx.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    return m, nt, p, cr, bp


def gravure_coaster():
    """Masque de gravure 100 × 100 mm (20 px/mm, haut de l'image = haut du dessous debout), d'après le plan client
    « Dessous bouteille dimensions » : cercle intérieur Ø ≈ 85 + médaillon festonné « sb » Ø ≈ 24 au centre."""
    from PIL import Image, ImageDraw
    f = TEX / "coaster_gravure_rond.png"
    if f.exists():
        return f.name
    k_ = 20; im = Image.new("L", (100 * k_, 100 * k_), 0); d = ImageDraw.Draw(im)
    c_ = 50 * k_
    for r_, v_ in ((42.6, 255), (42.05, 0)):  # cercle gravé Ø 84,6, trait 0,55 mm
        d.ellipse((c_ - r_ * k_, c_ - r_ * k_, c_ + r_ * k_, c_ + r_ * k_), fill=v_)
    med = Image.open(TEX / "etui_dessus_mask.png").convert("L"); w_, h_ = med.size
    med = med.crop((w_ // 2 - 300, h_ // 2 - 300, w_ // 2 + 300, h_ // 2 + 300)).point(lambda v: 255 if v > 128 else 0)
    med = med.crop(med.getbbox()); D_ = int(24 * k_); med = med.resize((D_, int(med.height * D_ / med.width)))
    im.paste(255, (c_ - med.width // 2, c_ - med.height // 2), med)
    im.save(f)
    return f.name


FESTON = Point(0, 0).buffer(50.0, quad_segs=48)  # rév. 6 : rond Ø 100, forme du plan client (plus de festons)
Y_TROU = -30.0  # trou de tige Ø 6 décalé vers le haut (repère local : -Y = haut une fois debout), le logo occupe le centre
if DESSOUS == "liege":
    # dessous de bouteille liège 6 mm (hyp.), découpe laser ronde Ø 100, trou Ø 6 pour la tige de fleur, logo gravé laser
    # sur la face avant (vers -Y), tranche brûlée plus foncée
    nom_g = gravure_coaster()
    m_face, nt_, p_, cr_, bp_ = mat_liege("Mat – Liège dessous, face gravée laser", "#6E4626", "#C99C69")
    tc_ = nt_.nodes.new("ShaderNodeTexCoord"); mp_ = nt_.nodes.new("ShaderNodeMapping")
    mp_.inputs["Scale"].default_value = (10, -10, 1); mp_.inputs["Location"].default_value = (0.5, 0.5, 0)
    nt_.links.new(tc_.outputs["Object"], mp_.inputs["Vector"])
    gi = img(nt_, nom_g, True); gi.extension = "CLIP"; nt_.links.new(mp_.outputs["Vector"], gi.inputs["Vector"])
    mx_ = nt_.nodes.new("ShaderNodeMix"); mx_.data_type = "RGBA"
    nt_.links.new(gi.outputs["Color"], mx_.inputs["Factor"]); nt_.links.new(cr_.outputs["Color"], mx_.inputs[6])
    mx_.inputs[7].default_value = hexc("#4A2C17"); nt_.links.new(mx_.outputs[2], p_.inputs["Base Color"])
    inv_ = nt_.nodes.new("ShaderNodeMath"); inv_.operation = "SUBTRACT"; inv_.inputs[0].default_value = 1.0
    nt_.links.new(gi.outputs["Color"], inv_.inputs[1])
    ad_ = nt_.nodes.new("ShaderNodeMath"); ad_.operation = "MULTIPLY_ADD"; ad_.inputs[2].default_value = 0.0
    nt_.links.new(bp_.inputs["Height"].links[0].from_socket, ad_.inputs[0]); ad_.inputs[1].default_value = 0.15
    ad2 = nt_.nodes.new("ShaderNodeMath"); ad2.operation = "ADD"
    nt_.links.new(ad_.outputs[0], ad2.inputs[0]); nt_.links.new(inv_.outputs[0], ad2.inputs[1])
    nt_.links.new(ad2.outputs[0], bp_.inputs["Height"]); bp_.inputs["Distance"].default_value = 0.0003
    m_dos = mat_liege("Mat – Liège dessous, dos", "#6E4626", "#C99C69")[0]
    m_tr = mat_liege("Mat – Liège tranche brûlée laser", "#2E1B0E", "#6A4426", grain=3500)[0]
    ds = plaque_trouee("Dessous de bouteille liège Ø 100", FESTON.difference(Point(0, Y_TROU).buffer(3.0, quad_segs=16)),
                       EP_DS, 0, m_dos, m_tr, m_face)
    COL_CAL.objects.unlink(ds); COL_CONT.objects.link(ds)
    bv_ = ds.modifiers.new("arête", "BEVEL"); bv_.width = 0.15 * S; bv_.segments = 2
    ds.location = V(-0.9, Y_DS, Z_DISQ + 50); ds.rotation_euler = (-math.pi / 2, 0, 0)
else:
    ds = tour("Dessous de bouteille Ø 100", [(0, 0.1), (0, 48), (1.5, 50), (12, 50), (12, 46), (10.5, 44), (10.5, 0.1)],
              mat=mat_simple("Mat – Céramique émaillée 567", C567, 0.12, coat=0.6))
    ds.location = V(-0.9, Y_DS - 6, Z_DISQ + 50); ds.rotation_euler = (-math.pi / 2, 0, 0)

# coasters liège Ø 80 × 3 (hyp. 4 pièces + film) : P1 debout au pied de la bouteille ; P2 à plat sous le dessous
liege = mat_simple("Mat – Liège", "#B98E5F", 0.85)
ln = liege.node_tree; lb = ln.nodes["Principled BSDF"]
nz = ln.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2500; nz.inputs["Detail"].default_value = 8
cr = ln.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = hexc("#8C6239"); cr.color_ramp.elements[1].color = hexc("#CFA676")
ln.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); ln.links.new(cr.outputs["Color"], lb.inputs["Base Color"])
FEST_CO = unary_union([Point(0, 0).buffer(33.0, quad_segs=32)] +
                      [Point(33.0 * math.cos(2 * math.pi * k / 18), 33.0 * math.sin(2 * math.pi * k / 18)).buffer(7.0, quad_segs=16)
                       for k in range(18)])  # Ø 80, 18 festons jointifs (planche client)


def impressions_sousbock():
    """4 faces imprimées 80 × 80 mm (20 px/mm) d'après la planche client « objets couleurs réelles » :
    1 crème + « sb » vert + filet ; 2 crème + logotype vert + bordure verte ; 3 vert + « sb » crème + filet clair ;
    4 vert + logotype crème + bordure crème. Haut de l'image = haut du coaster debout."""
    from PIL import Image, ImageDraw
    k_ = 20; N = 80 * k_; CR, VE, FI = (248, 247, 227), (4, 58, 43), (64, 140, 110)
    med = Image.open(TEX / "etui_dessus_mask.png").convert("L"); w_, h_ = med.size
    sb = med.crop((w_ // 2 - 130, h_ // 2 - 125, w_ // 2 + 70, h_ // 2 + 125)).point(lambda v: 255 if v > 128 else 0)
    sb = sb.crop(sb.getbbox()); hh = 14 * k_; sb = sb.resize((int(sb.width * hh / sb.height), hh))
    lg = Image.open(TEX / "_logo_crop.png").convert("L").point(lambda v: 255 if v > 128 else 0); lg = lg.crop(lg.getbbox())
    ww = 44 * k_; lg = lg.resize((ww, int(lg.height * ww / lg.width)))
    def px(g):
        return [((x + 40) * k_, (40 - y) * k_) for x, y in g.exterior.coords]
    noms = []
    for i, (fond, enc, motif, bord) in enumerate(((CR, VE, sb, ("filet", VE, 0.8, 0.35)), (CR, VE, lg, ("bande", VE, 0, 3.6)),
                                                  (VE, CR, sb, ("filet", FI, 2.0, 0.3)), (VE, CR, lg, ("bande", CR, 0, 2.4)))):
        f = TEX / f"coaster_sousbock_{i + 1}.png"; noms.append(f.name)
        if f.exists():
            continue
        im = Image.new("RGB", (N, N), fond); d = ImageDraw.Draw(im)
        typ, cb, ins, lw = bord
        if typ == "bande":
            d.polygon(px(FEST_CO.buffer(2)), fill=cb); d.polygon(px(FEST_CO.buffer(-lw)), fill=fond)
            if cb == CR:
                d.line(px(FEST_CO.buffer(-0.15)), fill=VE, width=int(0.25 * k_))
        else:
            d.line(px(FEST_CO.buffer(-ins)), fill=cb, width=max(2, int(lw * k_)))
        im.paste(enc, (N // 2 - motif.width // 2, N // 2 - motif.height // 2), motif)
        im.save(f)
    return noms


def mat_imprime_obj(nom, fichier, diam, miroir=False):
    """Impression posée en coordonnées objet (plaque centrée), image carrée = diam mm."""
    m, nt, p = nodes_principled(nom); p.inputs["Roughness"].default_value = 0.7; p.inputs["Specular IOR Level"].default_value = 0.25
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    k = 1000.0 / diam; mp.inputs["Scale"].default_value = (-k if miroir else k, -k, 1); mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    t = img(nt, fichier); t.extension = "EXTEND"; nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
    nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3000; nz.inputs["Detail"].default_value = 6
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.0001
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    return m


if COASTERS == "sousbock":
    # 4 coasters carton sous-bock 1,2 mm, découpe à la forme (festons), impression recto verso ; recto vers l'avant (-Y)
    faces = impressions_sousbock()
    m_tr_sb = mat_simple("Mat – Tranche carton sous-bock", "#D8D0BC", 0.95)
    for k, (r_, v_) in enumerate(((0, 1), (2, 3), (1, 0), (3, 2))):
        c_ = plaque_trouee(f"Coaster carton sous-bock 1,2 festonné – {k + 1}", FEST_CO, EP_CO, 0,
                           mat_imprime_obj(f"Mat – Sous-bock {k + 1} verso", faces[v_], 80, miroir=True), m_tr_sb,
                           mat_imprime_obj(f"Mat – Sous-bock {k + 1} recto", faces[r_], 80))
        COL_CAL.objects.unlink(c_); COL_CONT.objects.link(c_)
        c_.location = V(-0.9, Y_ENC[k], Z_DISQ + 40); c_.rotation_euler = (-math.pi / 2, 0, 0)
else:
    for k in range(4):
        c_ = tour(f"Coaster liège Ø 80 – {k + 1}", [(0, 0.1), (0, 39.4), (0.3, 40), (2.7, 40), (3, 39.4), (3, 0.1)], mat=liege)
        c_.location = V(-0.9, Y_ENC[k] - 1.5, Z_DISQ + 40); c_.rotation_euler = (-math.pi / 2, 0, 0)

# fleur ivoire et or sur carte 83,5 × 242 à deux passants (scène de référence) : corolle vers l'arrière
fl = bpy.data.objects.new("Fleur + carte (repère)", None); COL_CONT.objects.link(fl); fl.parent = plateau
fl.location = V(X_FL, 0, ZC - 1.2)  # carte retirée : passants fixés directement
bpy.data.objects.remove(bpy.data.objects["Carte amovible · quatre fentes"])
for o in bpy.data.collections[C_FLEUR].all_objects:
    if o.parent is None:
        o.parent = fl; o.matrix_parent_inverse = Matrix.Identity(4)
if FLEUR == "bleuet":  # on garde les 2 passants, la fleur ivoire est remplacée par le brin de bleuet
    import fleur_bleuet
    for o in list(bpy.data.collections[C_FLEUR].all_objects):
        if not o.name.startswith("Passant"):
            bpy.data.objects.remove(o)
    br_ = fleur_bleuet.construire(COL_CONT, fl, FLEUR_COUL)
    br_.location = V(0, 0, 1.2)  # posé sur le calage (fl est 1,2 mm sous le dessus)

# leaflet A6 posé sur le calage (sous la soie)
boite("Leaflet A6 105 × 148", (LV_W, LV_H, 0.5), (LV_X, LV_Y, ZC + 0.3), COL_CONT,
      {"+Z": mat_imprime("Mat – Livret A6 couverture", "livret-p1.png" if (TEX / "livret-p1.png").exists() else "leaflet.png"), "def": M["creme"]}, parent=plateau)

# papier de soie imprimé 330 × 330
soie_m = bpy.data.materials["Soie option B"]  # motif B vert clair sur ivoire translucide
N_ = 220 if HD else 120


def hauteur_contenu(x, y):
    h = None
    rr = r_bt(y - Y_PIED)
    if rr and abs(x - X_BT) < rr:  # bouteille
        h = ZR + R_BT + 0.3 + math.sqrt(max(0, rr * rr - (x - X_BT) ** 2))
    if True:
        if abs(x + 0.9) < 50 and Y_DS - 9 < y < Y_DS + 9:  # dessous céramique debout
            h = Z_DISQ + 50 + math.sqrt(max(0, 2500 - (x + 0.9) ** 2)) + 0.5
        elif abs(x + 0.9) < 40 and Y_ENC[0] - 4 < y < Y_ENC[-1] + 4:  # coasters debout
            h = Z_DISQ + 40 + math.sqrt(max(0, 1600 - (x + 0.9) ** 2)) + 0.5
        elif FLEUR == "bleuet" and any((x - X_FL - hx) ** 2 + (y - hy) ** 2 < 22 ** 2 for hx, hy, _ in ((2, 118, 0), (-30, 72, 0), (29, 90, 0))):
            h = ZC + 30  # têtes de bleuet
        elif FLEUR == "bleuet" and abs(x - X_FL) < 30 and -125 < y < 100:  # tiges et feuilles
            h = ZC + 5
        elif FLEUR == "bleuet":
            pass
        elif ((x - X_FL) / 48) ** 2 + ((y - 42) / 40) ** 2 < 1:  # corolle posée sur le calage (dôme)
            h = ZC + 4 + 32 * math.sqrt(1 - ((x - X_FL) / 48) ** 2 - ((y - 42) / 40) ** 2)
        elif abs(x - X_FL) < 22 and -125 < y < 20:  # tige, feuilles, passants
            h = ZC + 6
    return h


def soie_posee():
    """Soie posée sur le contenu, sans interpénétration : hauteur dure = lancer de rayons vertical sur la géométrie réelle
    (calage + contenu, élargie de 2 mailles pour les tiges fines), puis membrane relâchée avec un peu de gravité
    (tente entre les points hauts, retombe sur le calage), plis doux et froissé fin, re-bloquée au-dessus du contenu."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); inv = plateau.matrix_world.inverted()
    vs, ps = [], []
    for col in (COL_CONT, COL_CAL):
        for o in col.all_objects:
            if o.type not in ("MESH", "CURVE"):
                continue
            oe = o.evaluated_get(dg); me_ = oe.to_mesh()
            if me_ is None:
                continue
            M_ = inv @ oe.matrix_world; b0 = len(vs)
            vs += [(M_ @ v.co) / S for v in me_.vertices]
            ps += [[b0 + i for i in p_.vertices] for p_ in me_.polygons]
            oe.to_mesh_clear()
    tree = BVHTree.FromPolygons(vs, ps)
    n = N_ + 1; xs = np.linspace(-165, 165, n)
    dur = np.full((n, n), ZC)
    for j in range(n):
        for i in range(n):
            hit = tree.ray_cast(Vector((xs[i], xs[j], 400.0)), Vector((0, 0, -1)))
            if hit[0] is not None:
                dur[j, i] = max(hit[0].z, ZC - 8)
    d2 = dur.copy()  # élargissement (max sur ±2 mailles) : rien ne passe entre deux sommets
    for dj in range(-2, 3):
        for di in range(-2, 3):
            d2 = np.maximum(d2, np.roll(np.roll(dur, dj, 0), di, 1))
    dur = d2 + 0.9
    z = np.maximum(dur, ZC + 0.9)
    # soie plus raide (rév. 6, retour Clément : « la soie moule trop ») : enveloppe lissée large d'abord (la soie
    # fait pont entre les points hauts), puis relâchement long avec très peu de gravité
    cell = 330 / N_; rr = max(1, int(14 / cell))
    env = dur.copy()
    for _ in range(rr):  # dilatation ≈ 14 mm
        ep_ = np.pad(env, 1, mode="edge")
        env = np.maximum.reduce([env, ep_[:-2, 1:-1], ep_[2:, 1:-1], ep_[1:-1, :-2], ep_[1:-1, 2:]])
    for _ in range(3 * rr):  # lissage de l'enveloppe
        ep_ = np.pad(env, 1, mode="edge")
        env = 0.2 * (env + ep_[:-2, 1:-1] + ep_[2:, 1:-1] + ep_[1:-1, :-2] + ep_[1:-1, 2:])
    z = np.maximum(np.maximum(env - 3.0, dur), ZC + 0.9)
    it = 120 + 2 * N_
    for k in range(it):
        zp = np.pad(z, 1, mode="edge")
        z = 0.5 * z + 0.125 * (zp[:-2, 1:-1] + zp[2:, 1:-1] + zp[1:-1, :-2] + zp[1:-1, 2:]) - 0.012
        z = np.maximum(z, dur)
    X, Y = np.meshgrid(xs, xs); rnd = np.random.default_rng(11)
    libre = np.clip((z - dur) / 6.0, 0, 1)  # plis surtout là où la soie est tendue / en l'air
    pli = np.zeros_like(z)
    for _ in range(7):
        a_ = rnd.uniform(0, math.pi); lam = rnd.uniform(28, 70); ph = rnd.uniform(0, 6.3)
        pli += rnd.uniform(0.5, 1.4) * np.sin((X * math.cos(a_) + Y * math.sin(a_)) * 2 * math.pi / lam + ph) ** 3
    froisse = np.zeros_like(z)
    for _ in range(6):
        a_ = rnd.uniform(0, math.pi); lam = rnd.uniform(6, 14); ph = rnd.uniform(0, 6.3)
        froisse += 0.12 * np.sin((X * math.cos(a_) + Y * math.sin(a_)) * 2 * math.pi / lam + ph)
    z = z + pli * (0.25 + 0.75 * libre) + froisse
    bord = np.minimum.reduce([X + 165, 165 - X, Y + 165, 165 - Y])  # bords qui gondolent un peu
    z = z + np.clip(1 - bord / 18, 0, 1) ** 2 * (1.5 + 1.2 * np.sin(X / 23 + Y / 31))
    z = np.maximum(z, dur)
    return {(i, j): [xs[i], xs[j], float(z[j, i])] for j in range(n) for i in range(n)}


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


if VUE < 5 or VUE == 7:  # vues 5-6 : contrôle des jeux et gros plan, sans soie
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

if KIT:  # mode kit (lancer avec vue 5 : sans soie) : on garde calage + contenu, repère = dessous du fond
    for c_ in (COL_ETUI, COL_PLAT):
        for o in list(c_.objects):
            if o is not plateau:
                bpy.data.objects.remove(o)
    kit = bpy.data.collections.new(f"Kit calage simplifié · {'carton' if CALAGE == 'carton' else 'EVA'} · fond {RH:.0f}")
    sc.collection.children.link(kit)
    for c_ in (COL_CAL, COL_CONT):
        sc.collection.children.unlink(c_); kit.children.link(c_)
    link(plateau, kit); plateau.location = (0, 0, 0)
    for c_ in (COL_ETUI, COL_PLAT, COL_STUDIO):
        bpy.data.collections.remove(c_)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=KIT, compress=True)
    print("KIT", KIT, kit.name)
    raise SystemExit(0)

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


if VUE == 10:  # packshot : bouteille debout à côté du dessous liège posé à plat, bleuet piqué dans le trou excentré
    import fleur_bleuet
    for o in bpy.data.objects:  # (all_objects des collections : cache périmé après suppression de la fleur ivoire)
        if o is not sol and o.type not in ("CAMERA", "LIGHT"):
            o.hide_render = True
    garde = set(BT_OBJS) | {ds}
    for o in garde:
        o.hide_render = False
    bt.parent = None
    bt.matrix_basis = (Matrix.Translation(V(60, 35, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(-math.pi / 2, 4, "Y")
                       @ Matrix.Translation(-SRC_BASE))
    ds.parent = None; ds.matrix_parent_inverse = Matrix.Identity(4)
    ds.location = V(-70, -20, EP_DS / 2); ds.rotation_euler = (math.pi, 0, 0)  # face gravée en haut, trou vers l'arrière
    pied = bpy.data.objects.new("Bleuet debout (repère)", None); COL_STUDIO.objects.link(pied)
    pied.matrix_basis = Matrix.Translation(V(-70, -20 - Y_TROU, 2.0)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Translation(V(0, 125, 0))
    b2 = fleur_bleuet.construire(COL_STUDIO, pied, FLEUR_COUL if FLEUR == "bleuet" else "bleu", graine=5)
    for o in b2.children_recursive:
        o.hide_render = False
    sol.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = hexc("#ECE8DF")
    w.node_tree.nodes["Background"].inputs[0].default_value = hexc("#EFEBE3"); w.node_tree.nodes["Background"].inputs[1].default_value = 0.3
    lampe("Clé douce", (-0.6, -0.7, 0.9), (0, 0, 0.12), 32, 1.2)
    lampe("Remplissage", (0.8, -0.4, 0.4), (0, 0, 0.12), 10, 1.2)
    lampe("Contre", (0.1, 0.9, 0.7), (0, 0, 0.15), 22, 1.0)
    viser((0.06, -0.95, 0.34), (-0.005, 0.0, 0.15), 50)
    cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 0.97; cam_d.dof.aperture_fstop = 8
elif VUE == 4:
    viser((0.11, -0.30, 0.30), (0.0, -0.02, 0.148), 70)
    cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 0.33; cam_d.dof.aperture_fstop = 8
    lampe("Rasante gauche", (-0.7, -0.05, 0.175), (0, 0, 0.148), 45, 0.2)
    lampe("Reflet vernis (miroir caméra)", (-0.15, 0.36, 0.355), (0, -0.02, 0.148), 6, 0.12)
    lampe("Débouchage", (0.5, -0.5, 0.7), (0, 0, 0.1), 6, 1.0)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.03
    M["dessus"].node_tree.nodes["Bump"].inputs["Strength"].default_value = 0.8
    pb_ = M["dessus"].node_tree.nodes["Principled BSDF"]; pb_.inputs["Specular IOR Level"].default_value = 0.12
    M["dessus"].node_tree.nodes["Map Range"].inputs["To Min"].default_value = 0.78
elif VUE != 10:
    lampe("Clé", (-0.9, -0.9, 1.3), (0.1, 0, 0), 85, 1.4)
    lampe("Remplissage", (1.2, -0.5, 0.6), (0.1, 0, 0.05), 22, 1.6)
    lampe("Contre", (0.2, 1.2, 1.0), (0.1, 0, 0.05), 45, 1.2)
    if VUE == 1:
        viser((0.52, -0.80, 0.56), (0.0, 0.0, 0.055), 50)
    elif VUE == 2:
        viser((0.70, -0.92, 0.70), (0.10, 0.0, 0.05), 46)
    elif VUE in (3, 7):
        viser((0.36, -0.66, 1.12), (0.23, 0.03, 0.04), 42)
    elif VUE == 6:  # gros plan encoches coasters + passants de la carte fleur
        o_ = plateau.location
        c_loc, c_cib = Vector((o_.x + 0.30, o_.y - 0.36, o_.z + 0.50)), Vector((o_.x + 0.05, o_.y + 0.0, o_.z + 0.05))
        viser(c_loc, c_cib, 42)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = (c_cib - c_loc).length; cam_d.dof.aperture_fstop = 8
    elif VUE == 9:  # gros plan dessous de bouteille (face avant, logo)
        o_ = plateau.location
        c_cib = Vector((o_.x - 0.9 * S + 0.005, o_.y + Y_DS * S, o_.z + (Z_DISQ + 72) * S))
        c_loc = c_cib + Vector((0.07, -0.20, 0.11))
        viser(c_loc, c_cib, 60)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = (c_cib - c_loc).length; cam_d.dof.aperture_fstop = 5.6
    elif VUE == 8:  # gros plan fleur sur le calage
        o_ = plateau.location
        c_cib = Vector((o_.x + X_FL * S, o_.y + 0.07, o_.z + ZC * S + 0.012))
        c_loc = c_cib + Vector((0.16, -0.22, 0.24))
        viser(c_loc, c_cib, 55)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = (c_cib - c_loc).length; cam_d.dof.aperture_fstop = 5.6
    else:  # vue de dessus orthographique du tiroir sorti
        cx = plateau.location.x
        cam.location = (cx, 0, 1.2); cam.rotation_euler = (0, 0, 0)
        cam_d.type = "ORTHO"; cam_d.ortho_scale = 0.40

# ───────────────────────── rendu ─────────────────────────
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 10; sc.cycles.transmission_bounces = 10
sc.render.resolution_x, sc.render.resolution_y = (1000, 1000) if VUE == 5 else (1280, 720)
if HD:
    sc.render.resolution_x *= 2; sc.render.resolution_y *= 2
    sc.cycles.adaptive_threshold = 0.008; sc.render.film_transparent = False
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"
nom = {1: "v1-ferme-3-4", 2: "v2-rabat-ouvert-tiroir-mi-sorti", 3: "v3-tiroir-sorti-contenu", 4: "v4-detail-vernis-selectif", 5: "v5-dessus-controle-jeux", 6: "v6-gros-plan-encoches-passants", 7: "v7-tiroir-sorti-soie-posee", 8: "v8-gros-plan-fleur", 9: "v9-gros-plan-dessous-bouteille", 10: "v10-produit-bouteille-dessous-liege-fleur"}[VUE]
suffixe = "" if VUE in (1, 4) else f"-plateau-{PLATEAU}" + ("" if VUE == 2 else f"-{'P1-calage-carton' if CALAGE == 'carton' else 'P2-calage-EVA'}")
suffixe += f"-fleur-bleuet-{FLEUR_COUL}" if FLEUR == "bleuet" and VUE not in (1, 4) else ""
suffixe += "-dessous-liege" if DESSOUS == "liege" and VUE not in (1, 4) else ""
suffixe += "-coasters-sous-bock" if COASTERS == "sousbock" and VUE not in (1, 4) else ""
if VUE == 10:
    suffixe = f"-fleur-bleuet-{FLEUR_COUL}"
fichier = OUT / f"secret-beautanic-coffret-v5-abordable-{nom}{suffixe}-{'hd' if HD else 'lowres'}-15-12-2026"
sc.render.filepath = str(fichier) + ".png"
bpy.ops.render.render(write_still=True)
if VUE == 3:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(fichier) + ".blend", compress=True)
print("RENDU", fichier)
