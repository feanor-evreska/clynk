"""Fleur artificielle type bleuet, brin « single » à 3 têtes, modélisée d'après la photo catalogue fournie par Clément.
Produit d'origine ≈ 12 × 12 × 66 cm : tige recoupée à ≈ 260 mm pour tenir dans le coffret (hypothèse).
Brin couché à plat : tige le long de +Y local (pied à y = -125, tête principale vers +130), z = hauteur au-dessus du support.
Tout en mm, converti en m (S). Têtes : involucre écailleux vert-gris, couronne de fleurons en entonnoir frangé, cœur sombre.
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix

S = 0.001
COULEURS = {  # fleurons, cœur, pointes d'étamines
    "bleu": ("#2C46A6", "#24205E", "#B9C4F0"),
    "blanc": ("#F1EEE6", "#6E6A8E", "#FFFFFF"),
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
    if bruit:  # variation de teinte (écailles, nervures)
        tx = nt.nodes.new("ShaderNodeTexVoronoi"); tx.inputs["Scale"].default_value = bruit[0]
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = _hex(bruit[1]); cr.color_ramp.elements[1].color = _hex(coul)
        cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[1].position = 0.35
        nt.links.new(tx.outputs["Distance"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    return m


def _obj(nom, me, coll, parent, mat):
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(nom, me); coll.objects.link(o); o.parent = parent
    return o


def _fleuron_mesh(nom, L=14.0, lobes=6, seg=24):
    """Fleuron ligulé en entonnoir : tube fin qui s'évase, bord découpé en dents (axe +Z local, base à 0)."""
    prof = [(0, 0.45), (0.45 * L, 0.6), (0.65 * L, 1.0), (0.8 * L, 2.0), (0.92 * L, 3.2), (L, 4.3)]
    bm = bmesh.new(); rings = []
    for i, (z, r) in enumerate(prof):
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            zz, rr = z, r
            if i == len(prof) - 1:  # dents du bord : pointes longues, creux profonds
                d = abs(math.cos(lobes * a / 2)) ** 3
                zz += 2.6 * d - 0.6; rr *= 0.9 + 0.22 * d
            ring.append(bm.verts.new((rr * math.cos(a) * S, rr * math.sin(a) * S, zz * S)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    return me


def _feuille_mesh(nom, pts, larg=2.6, n=24):
    """Feuille linéaire étroite (type graminée) le long d'une courbe quadratique pts = [p0, p1, p2] (mm)."""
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


def _tige(nom, pts, rayon, coll, parent, mat):
    cu = bpy.data.curves.new(nom, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = rayon * S; cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = Vector(co) * S; bp.handle_left_type = bp.handle_right_type = "AUTO"
    cu.materials.append(mat)
    o = bpy.data.objects.new(nom, cu); coll.objects.link(o); o.parent = parent
    return o


def _tete(nom, centre, axe, echelle, coll, parent, mats, rnd):
    """Capitule : involucre écailleux + couronne de fleurons + cœur. centre/axe en mm (repère du brin)."""
    axe = Vector(axe).normalized()
    rep = bpy.data.objects.new(nom, None); coll.objects.link(rep); rep.parent = parent
    rep.matrix_basis = Matrix.Translation(Vector(centre) * S) @ axe.to_track_quat("Z", "Y").to_matrix().to_4x4()
    # involucre : ovoïde vert-gris, écailles en voronoï
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1)
    inv = bpy.context.active_object; inv.name = nom + " – involucre"
    for c in list(inv.users_collection):
        c.objects.unlink(inv)
    coll.objects.link(inv); inv.parent = rep
    inv.scale = Vector((4.8, 4.8, 6.5)) * echelle * S; inv.location = Vector((0, 0, -5.0)) * echelle * S
    inv.data.materials.append(mats["involucre"])
    for p in inv.data.polygons:
        p.use_smooth = True
    # fleurons ligulés en couronne (2 rangs)
    me_f = _fleuron_mesh(nom + " – fleuron", L=14.0 * echelle)
    n = int(13 * echelle + 3)
    for rang, (pol, k_n, dz) in enumerate(((68, n, 0.0), (42, max(6, n // 2), 0.8))):
        for k in range(k_n):
            az = 2 * math.pi * (k + 0.5 * rang) / k_n + rnd.uniform(-0.12, 0.12)
            el = math.radians(pol + rnd.uniform(-8, 8))
            d = Vector((math.sin(el) * math.cos(az), math.sin(el) * math.sin(az), math.cos(el)))
            o = bpy.data.objects.new(f"{nom} – fleuron {rang}.{k}", me_f); coll.objects.link(o); o.parent = rep
            o.matrix_basis = (Matrix.Translation(Vector((0, 0, dz - 1.2)) * echelle * S + d * 1.0 * S)
                              @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
                              @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, "Z")
                              @ Matrix.Diagonal((1, 1, rnd.uniform(0.85, 1.08), 1)))
    if not me_f.materials:
        me_f.materials.append(mats["fleuron"])
        for p in me_f.polygons:
            p.use_smooth = True
    # cœur : petits tubes sombres serrés + pointes claires (étamines)
    me_c = _fleuron_mesh(nom + " – fleuron central", L=6.0 * echelle, lobes=5, seg=10)
    me_c.materials.append(mats["coeur"])
    for k in range(int(16 * echelle)):
        az = rnd.uniform(0, 6.28); el = math.radians(rnd.uniform(0, 32))
        d = Vector((math.sin(el) * math.cos(az), math.sin(el) * math.sin(az), math.cos(el)))
        o = bpy.data.objects.new(f"{nom} – cœur {k}", me_c); coll.objects.link(o); o.parent = rep
        o.matrix_basis = Matrix.Translation((Vector((0, 0, 1.2)) * echelle + d * 1.5) * S) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
    et = bpy.context.active_object
    for c in list(et.users_collection):
        c.objects.unlink(et)
    me_e = et.data; bpy.data.objects.remove(et); me_e.materials.append(mats["etamine"])
    for k in range(int(10 * echelle)):
        az = rnd.uniform(0, 6.28); r_ = rnd.uniform(0, 2.2) * echelle
        o = bpy.data.objects.new(f"{nom} – étamine {k}", me_e); coll.objects.link(o); o.parent = rep
        o.location = Vector((r_ * math.cos(az), r_ * math.sin(az), 6.8 * echelle)) * S; o.scale = Vector((0.45, 0.45, 0.45)) * S
    return rep


def construire(coll, parent, couleur="bleu", graine=3):
    """Construit le brin couché dans coll, enfant de parent. Retourne le repère du brin."""
    rnd = random.Random(graine)
    cf, cc, ce = COULEURS[couleur]
    mats = {
        "fleuron": _mat(f"Mat – Bleuet fleurons {couleur} (tissu)", cf, 0.62, sss=0.25, sheen=0.4),
        "coeur": _mat(f"Mat – Bleuet cœur {couleur}", cc, 0.6, sheen=0.3),
        "etamine": _mat(f"Mat – Bleuet étamines {couleur}", ce, 0.5),
        "involucre": _mat("Mat – Bleuet involucre écailleux", "#7F8C62", 0.7, bruit=(1400, "#3E3F28")),
        "tige": _mat("Mat – Bleuet tige gainée", "#7A8450", 0.55),
        "feuille": _mat("Mat – Bleuet feuille", "#6F7C48", 0.6, sss=0.15),
    }
    br = bpy.data.objects.new(f"Bleuet artificiel 3 têtes ({couleur})", None); coll.objects.link(br); br.parent = parent
    zt = 1.6  # tige couchée : rayon au-dessus du support
    # têtes : principale en haut, deux plus petites plus bas de part et d'autre ; axe un peu relevé pour montrer la corolle
    T = [((2, 118, 13), (0.05, 0.93, 0.3), 1.0), ((-30, 72, 11), (-0.5, 0.78, 0.3), 0.8), ((29, 90, 11.5), (0.48, 0.8, 0.3), 0.85)]
    for i, (c, a, e) in enumerate(T):
        _tete(f"Bleuet – tête {i + 1}", c, a, e, coll, br, mats, rnd)
    def pied(c, a, e):  # base de l'involucre
        return Vector(c) - Vector(a).normalized() * 10.5 * e
    p0, p1, p2 = (pied(*t) for t in T)
    _tige("Bleuet – tige principale", [(0, -125, zt), (1, -40, zt), (1.5, 30, zt), (2, 80, zt + 1), (p0.x, p0.y - 6, p0.z - 3), tuple(p0)], 1.5,
          coll, br, mats["tige"])
    _tige("Bleuet – branche gauche", [(1, 0, zt), (-10, 30, zt), (-22, 52, zt + 1), (p1.x + 2, p1.y - 6, p1.z - 3), tuple(p1)], 1.1,
          coll, br, mats["tige"])
    _tige("Bleuet – branche droite", [(1.3, 20, zt), (12, 48, zt), (21, 68, zt + 1), (p2.x - 2, p2.y - 6, p2.z - 3), tuple(p2)], 1.1,
          coll, br, mats["tige"])
    # feuilles linéaires alternes, partant des nœuds, légèrement décollées du support
    for k, (y0, s, L, ang) in enumerate(((-95, 1, 60, 14), (-70, -1, 70, 12), (-40, 1, 85, 10), (-15, -1, 80, 11), (5, 1, 75, 16),
                                       (25, -1, 70, 18), (45, 1, 60, 20), (35, -1, 50, 30), (60, 1, 45, 26), (85, -1, 35, 22))):
        a = math.radians(ang) * s
        d = Vector((math.sin(a), math.cos(a), 0))
        base = Vector((1.2 * s, y0, zt + 0.6))
        pts = [base, base + d * L * 0.5 + Vector((s * L * 0.08, 0, 1.5 + rnd.uniform(0, 1.5))), base + d * L + Vector((s * L * 0.22, 0, 0.4))]
        _obj(f"Bleuet – feuille {k + 1}", _feuille_mesh(f"Bleuet – feuille {k + 1}", pts, larg=rnd.uniform(2.2, 3.0)), coll, br, mats["feuille"])
    return br
