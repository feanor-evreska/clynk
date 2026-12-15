"""Fleur artificielle type bleuet (« fleur azur »), brin à 3 têtes + 2 boutons, d'après les photos de référence
de Clément (Dropbox design/fleur azur). Version 2 : fleurons en tissu.
- Chaque fleuron est un pétale plat de tissu fin, en entonnoir à la base et évasé vers la pointe, qui se termine par
  4 à 5 dents irrégulières. Il retombe légèrement.
- Couleur bleu pervenche : plus foncé à la base, pointes plus claires. Le tissu est translucide, avec un léger velouté.
- Cœur : étamines longues et courbes, violet très foncé.
- Involucre vert, petit et écailleux. Tiges fines, feuilles linéaires très étroites, 2 boutons (pétales serrés).
Produit d'origine ≈ 12 × 12 × 66 cm : tige recoupée à ≈ 260 mm pour tenir dans le coffret (hypothèse).
Brin couché : tige le long de +Y local (pied à y = -125, têtes vers +70…+130), z = hauteur au-dessus du support.
Têtes tournées vers le haut (comme une fleur artificielle posée) et relevées pour qu'aucun pétale ne passe sous le support.
Tout en mm, converti en m (S).
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix

S = 0.001
COULEURS = {  # base du pétale, milieu, pointe, étamines
    "bleu": ("#3C4CB4", "#6E80DA", "#B4BEF2", "#2A1F55"),
    "blanc": ("#D9D6CF", "#EEEBE4", "#FBFAF6", "#4A4560"),
}


def _hex(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0])


def _mat(nom, coul, rough, sss=0.0, sheen=0.0, bruit=None):
    m = bpy.data.materials.get(nom)
    if m:
        return m
    m = bpy.data.materials.new(nom); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = _hex(coul); p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = 0.35
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss; p.inputs["Subsurface Radius"].default_value = (2, 1.2, 1.2)
        p.inputs["Subsurface Scale"].default_value = 0.002
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
    if bruit:  # variation de teinte (écailles)
        tx = nt.nodes.new("ShaderNodeTexVoronoi"); tx.inputs["Scale"].default_value = bruit[0]
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = _hex(bruit[1]); cr.color_ramp.elements[1].color = _hex(coul)
        cr.color_ramp.elements[1].position = 0.35
        nt.links.new(tx.outputs["Distance"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    return m


def _mat_petale(nom, base, milieu, pointe):
    """Tissu de pétale : dégradé base → pointe (UV v), trame fine en relief, translucide, velouté."""
    m = bpy.data.materials.get(nom)
    if m:
        return m
    m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree
    p = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    p.inputs["Roughness"].default_value = 0.6; p.inputs["Sheen Weight"].default_value = 0.5
    p.inputs["Sheen Roughness"].default_value = 0.35; p.inputs["Specular IOR Level"].default_value = 0.25
    uv = nt.nodes.new("ShaderNodeUVMap"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs["UV"], sp.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = _hex(base); e[1].position = 1.0; e[1].color = _hex(pointe)
    mid = e.new(0.45); mid.color = _hex(milieu)
    nt.links.new(sp.outputs["Y"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    # trame du tissu (fils croisés ≈ 0,15 mm) en léger relief
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w1 = nt.nodes.new("ShaderNodeTexWave"); w1.inputs["Scale"].default_value = 6500; w1.bands_direction = "X"
    w2 = nt.nodes.new("ShaderNodeTexWave"); w2.inputs["Scale"].default_value = 6500; w2.bands_direction = "Y"
    for w in (w1, w2):
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"
    nt.links.new(w1.outputs["Fac"], ad.inputs[0]); nt.links.new(w2.outputs["Fac"], ad.inputs[1])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15; bp.inputs["Distance"].default_value = 0.00003
    nt.links.new(ad.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    # translucidité du tissu fin
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent"); nt.links.new(cr.outputs["Color"], tr.inputs["Color"])
    nt.links.new(bp.outputs["Normal"], tr.inputs["Normal"])
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs["Fac"].default_value = 0.3
    nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def _obj(nom, me, coll, parent, mat=None):
    if mat and not me.materials:
        me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(nom, me); coll.objects.link(o); o.parent = parent
    return o


def _petale_mesh(nom, L, larg, rnd, nu=9, nt_=14):
    """Pétale de tissu le long de +Z local, base en entonnoir (bords enroulés), évasé vers la pointe,
    bout à 4-5 dents irrégulières, léger creux et retombée vers -Y en bout. UV : u en travers, v le long."""
    nd = rnd.choice((4, 5)); hd = [rnd.uniform(1.2, 3.2) for _ in range(nd)]
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); G = []
    for i in range(nt_ + 1):
        t = i / nt_; row = []
        for k in range(nu):
            u = -1 + 2 * k / (nu - 1)
            fu = (u + 1) / 2 * nd; kd = min(nd - 1, int(fu)); fr = fu - kd
            dent = hd[kd] * (1 - abs(fr - 0.5) * 2)  # dent triangulaire
            z = t * (L + dent * t ** 6)
            w = 0.35 + (larg / 2 - 0.35) * min(1, t * 1.25) ** 0.8
            enr = max(0.0, 1 - t / 0.3)  # enroulement en entonnoir à la base
            a = u * (math.pi / 2) * (0.35 + 0.65 * enr)
            x = w * math.sin(a) / max(0.35, (math.pi / 2) * (0.35 + 0.65 * enr)) * (math.pi / 2)
            y = -w * (1 - math.cos(a)) * 0.6 + 0.45 * (u * u) * t - 3.2 * t ** 2.2  # creux + retombée
            x += 0.25 * math.sin(7 * t + u * 3)  # ondulation du tissu
            row.append(bm.verts.new((x * S, y * S, z * S)))
        G.append(row)
    for i in range(nt_):
        for k in range(nu - 1):
            f = bm.faces.new((G[i][k], G[i][k + 1], G[i + 1][k + 1], G[i + 1][k]))
            for lp, (a, b) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))):
                lp[uvl].uv = (b / (nu - 1), a / nt_)
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    return me


def _feuille_mesh(nom, pts, larg=2.0, n=24):
    """Feuille linéaire étroite le long d'une courbe quadratique pts = [p0, p1, p2] (mm)."""
    p0, p1, p2 = [Vector(p) for p in pts]
    bm = bmesh.new(); prev = None
    for i in range(n + 1):
        t = i / n
        c = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
        d = (2 * (1 - t) * (p1 - p0) + 2 * t * (p2 - p1)).normalized()
        nrm = Vector((-d.y, d.x, 0)).normalized()
        w = larg * (0.55 + 0.45 * math.sin(math.pi * min(1, t * 1.15))) * (1 - t ** 3)
        a = bm.verts.new((c - nrm * w / 2 + Vector((0, 0, 0.25 * w))) * S); b = bm.verts.new((c + nrm * w / 2) * S)
        if prev:
            bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    return me


def _tige(nom, pts, rayon, coll, parent, mat, res=3):
    cu = bpy.data.curves.new(nom, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = rayon * S; cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = Vector(co) * S; bp.handle_left_type = bp.handle_right_type = "AUTO"
    cu.materials.append(mat)
    o = bpy.data.objects.new(nom, cu); coll.objects.link(o); o.parent = parent
    return o


def _sphere(nom, coll, parent, mat, seg=20, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1)
    o = bpy.context.active_object; o.name = nom
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o); o.parent = parent
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def _tete(nom, centre, axe, e, coll, parent, mats, rnd, petales):
    """Capitule en tissu : involucre, 3 couronnes de pétales (~41), étamines courbes sombres.
    Retourne (repère, base de l'involucre en coordonnées du brin)."""
    axe = Vector(axe).normalized()
    rep = bpy.data.objects.new(nom, None); coll.objects.link(rep); rep.parent = parent
    R = axe.to_track_quat("Z", "Y").to_matrix().to_4x4()
    inv = _sphere(nom + " – involucre", coll, rep, mats["involucre"])
    inv.scale = Vector((3.9, 3.9, 5.0)) * e * S; inv.location = Vector((0, 0, -3.8)) * e * S
    objs = [inv]
    for rang, (n, pol, dz, ech) in enumerate(((19, 78, 0.0, 1.0), (14, 56, 0.9, 0.9), (8, 30, 1.8, 0.72))):
        for k in range(n):
            az = 2 * math.pi * (k + 0.5 * rang + rnd.uniform(-0.2, 0.2)) / n
            el = math.radians(pol + rnd.uniform(-10, 10))
            d = Vector((math.sin(el) * math.cos(az), math.sin(el) * math.sin(az), math.cos(el)))
            o = bpy.data.objects.new(f"{nom} – pétale {rang}.{k}", rnd.choice(petales)); coll.objects.link(o); o.parent = rep
            sc_ = e * ech * rnd.uniform(0.88, 1.1)
            o.matrix_basis = (Matrix.Translation((Vector((0, 0, dz - 1.0)) * e + d * 1.6 * e) * S)
                              @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
                              @ Matrix.Rotation(rnd.uniform(-0.35, 0.35), 4, "Z") @ Matrix.Diagonal((sc_, sc_, sc_, 1)))
            objs.append(o)
    for k in range(int(13 * e)):  # étamines longues et courbes, violet très foncé, petite tête renflée
        az = rnd.uniform(0, 6.28); r0 = rnd.uniform(0, 1.8) * e; L = rnd.uniform(8, 12.5) * e
        b = Vector((r0 * math.cos(az), r0 * math.sin(az), 0.5 * e))
        dv = Vector((math.cos(az), math.sin(az), 0)) * rnd.uniform(0.35, 0.8) * L
        pts = [b, b + Vector((0, 0, 0.55 * L)) + dv * 0.3, b + Vector((0, 0, 0.8 * L)) + dv]
        objs.append(_tige(f"{nom} – étamine {k}", [tuple(p) for p in pts], 0.32 * e, coll, rep, mats["etamine"], res=1))
    rep.matrix_basis = Matrix.Translation(Vector(centre) * S) @ R
    # relève la tête si un pétale passe sous le support (z < 0,4 mm dans le repère du brin)
    zmin = 1e9; Mr = rep.matrix_basis
    for o in objs:
        if o.type != "MESH":
            continue
        Mo = Mr @ o.matrix_basis
        vs_ = o.data.vertices
        for i_ in range(0, len(vs_), 3):
            zmin = min(zmin, (Mo @ vs_[i_].co).z / S)
    if zmin < 0.4:
        rep.matrix_basis = Matrix.Translation(Vector((0, 0, 0.4 - zmin)) * S) @ rep.matrix_basis
    base = rep.matrix_basis @ (Vector((0, 0, -9.5 * e)) * S)
    return rep, base / S


def _bouton(nom, centre, axe, e, coll, parent, mats, petales, rnd):
    """Bouton : involucre ovoïde, quelques petits pétales serrés qui pointent au sommet."""
    axe = Vector(axe).normalized()
    rep = bpy.data.objects.new(nom, None); coll.objects.link(rep); rep.parent = parent
    rep.matrix_basis = Matrix.Translation(Vector(centre) * S) @ axe.to_track_quat("Z", "Y").to_matrix().to_4x4()
    inv = _sphere(nom + " – involucre", coll, rep, mats["involucre"])
    inv.scale = Vector((3.4, 3.4, 4.8)) * e * S
    for k in range(7):
        az = 2 * math.pi * k / 7 + rnd.uniform(-0.2, 0.2); el = math.radians(rnd.uniform(8, 22))
        d = Vector((math.sin(el) * math.cos(az), math.sin(el) * math.sin(az), math.cos(el)))
        o = bpy.data.objects.new(f"{nom} – pétale {k}", rnd.choice(petales)); coll.objects.link(o); o.parent = rep
        sc_ = 0.3 * e
        o.matrix_basis = (Matrix.Translation((Vector((0, 0, 2.6)) * e + d * 1.0) * S) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
                          @ Matrix.Diagonal((sc_ * 0.7, sc_, sc_, 1)))
    return (rep.matrix_basis @ (Vector((0, 0, -4.8 * e)) * S)) / S


def construire(coll, parent, couleur="bleu", graine=3):
    """Construit le brin couché dans coll, enfant de parent. Retourne le repère du brin."""
    rnd = random.Random(graine)
    cb, cm, cp, ce = COULEURS[couleur]
    mats = {
        "petale": _mat_petale(f"Mat – Bleuet pétales tissu {couleur}", cb, cm, cp),
        "etamine": _mat(f"Mat – Bleuet étamines {couleur}", ce, 0.45, sheen=0.3),
                "involucre": _mat("Mat – Bleuet involucre écailleux", "#7A8A5C", 0.7, bruit=(1400, "#3E4A2A")),
        "tige": _mat("Mat – Bleuet tige gainée", "#7C8C58", 0.55),
        "feuille": _mat("Mat – Bleuet feuille", "#76875A", 0.6, sss=0.15),
    }
    petales = [_petale_mesh(f"Bleuet – pétale {k}", rnd.uniform(14.5, 17.5), rnd.uniform(6.0, 7.5), rnd) for k in range(6)]
    for me in petales:
        me.materials.append(mats["petale"])
        for p in me.polygons:
            p.use_smooth = True
    br = bpy.data.objects.new(f"Bleuet artificiel 3 têtes ({couleur})", None); coll.objects.link(br); br.parent = parent
    zt = 1.1  # tige couchée : rayon au-dessus du support
    T = [((2, 116, 15), (0.05, 0.62, 0.78), 1.25), ((-34, 70, 13), (-0.4, 0.5, 0.77), 1.0), ((32, 88, 13), (0.42, 0.5, 0.76), 1.05)]
    bases = [_tete(f"Bleuet – tête {i + 1}", c, a, e, coll, br, mats, rnd, petales)[1] for i, (c, a, e) in enumerate(T)]
    bt = [_bouton("Bleuet – bouton 1", (-16, 38, 5.5), (-0.5, 0.85, 0.15), 1.0, coll, br, mats, petales, rnd),
          _bouton("Bleuet – bouton 2", (19, 52, 5.5), (0.55, 0.82, 0.15), 0.9, coll, br, mats, petales, rnd)]
    p0, p1, p2 = bases
    _tige("Bleuet – tige principale", [(0, -125, zt), (1, -40, zt), (1.5, 30, zt), (2, 78, zt + 1), (p0.x, p0.y - 8, p0.z - 4), tuple(p0)], 1.1,
          coll, br, mats["tige"])
    _tige("Bleuet – branche gauche", [(1, 0, zt), (-12, 30, zt), (-24, 50, zt + 1), (p1.x + 2, p1.y - 7, p1.z - 4), tuple(p1)], 0.8,
          coll, br, mats["tige"])
    _tige("Bleuet – branche droite", [(1.3, 18, zt), (13, 46, zt), (23, 66, zt + 1), (p2.x - 2, p2.y - 7, p2.z - 4), tuple(p2)], 0.8,
          coll, br, mats["tige"])
    _tige("Bleuet – pédoncule bouton 1", [(1, 5, zt), (-8, 22, zt), tuple(bt[0])], 0.55, coll, br, mats["tige"])
    _tige("Bleuet – pédoncule bouton 2", [(1.4, 25, zt), (10, 38, zt), tuple(bt[1])], 0.55, coll, br, mats["tige"])
    # feuilles linéaires très étroites, alternes, partant des nœuds
    for k, (y0, s, L, ang) in enumerate(((-95, 1, 55, 14), (-72, -1, 65, 12), (-45, 1, 80, 10), (-20, -1, 75, 12), (0, 1, 70, 16),
                                       (18, -1, 65, 20), (40, 1, 55, 22), (30, -1, 45, 30), (58, 1, 40, 26), (80, -1, 32, 24),
                                       (-60, 1, 40, 30), (10, -1, 38, 34))):
        a = math.radians(ang) * s
        d = Vector((math.sin(a), math.cos(a), 0))
        base = Vector((1.0 * s, y0, zt + 0.5))
        pts = [base, base + d * L * 0.5 + Vector((s * L * 0.08, 0, 1.2 + rnd.uniform(0, 1.5))), base + d * L + Vector((s * L * 0.22, 0, 0.4))]
        _obj(f"Bleuet – feuille {k + 1}", _feuille_mesh(f"Bleuet – feuille {k + 1}", pts, larg=rnd.uniform(1.6, 2.3)), coll, br, mats["feuille"])
    return br
