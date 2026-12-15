"""Secret Beautanic – coasters verres, rendus produit seuls.

Usage : python -I 04_coasters.py <tex> <out> <papier|moule> [samples]
  papier : 4 coasters carton sous-bock 1,2 mm festonnés, imprimés recto verso, vue du dessus
           (rang du haut = recto, rang du bas = verso des mêmes coasters).
  moule  : version premium en liège aggloméré moulé : festons arrondis, bord relevé, logo en débossage.
Env : SB_HD=1 (2560 × 1440, sinon 1280 × 720).
"""
import sys, os, math, random
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from PIL import Image, ImageDraw, ImageFilter

TEX, OUT, MODE = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 64
HD = os.environ.get("SB_HD") == "1"
OUT.mkdir(parents=True, exist_ok=True)
S = 0.001
random.seed(3)


def V(*a):
    return Vector(a) * S


def hexc(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = bpy.data.collections.new("Coasters"); sc.collection.children.link(COL)

FEST_CO = unary_union([Point(0, 0).buffer(33.0, quad_segs=32)] +
                      [Point(33.0 * math.cos(2 * math.pi * k / 18), 33.0 * math.sin(2 * math.pi * k / 18)).buffer(7.0, quad_segs=16)
                       for k in range(18)])  # Ø 80, 18 festons (planche client)


def nodes_principled(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; return m, nt, nt.nodes["Principled BSDF"]


def img(nt, file, non_color=False):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(str(TEX / file) if not Path(file).is_absolute() else file, check_existing=True)
    if non_color:
        n.image.colorspace_settings.name = "Non-Color"
    return n


def mat_simple(name, color, rough=0.6):
    m, nt, p = nodes_principled(name)
    p.inputs["Base Color"].default_value = hexc(color); p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = 0.3
    return m


def mat_imprime_obj(nom, fichier, diam, miroir=False):
    m, nt, p = nodes_principled(nom); p.inputs["Roughness"].default_value = 0.72; p.inputs["Specular IOR Level"].default_value = 0.25
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    k = 1000.0 / diam; mp.inputs["Scale"].default_value = (-k if miroir else k, k, 1); mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    t = img(nt, fichier); t.extension = "EXTEND"; nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
    nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3000; nz.inputs["Detail"].default_value = 6
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.0001
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    return m


def plaque(name, poly, ep, mats):
    """Plaque découpée (triangulation contrainte), centrée en z ; mats = (dessus, flanc, dessous)."""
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
        if not Polygon(c3).exterior.is_ccw:
            c3 = c3[::-1]
        bm.faces.new([vt(x, y, ep / 2) for x, y in c3])
        bm.faces.new([vt(x, y, -ep / 2) for x, y in reversed(c3)])
    for ring in [poly.exterior] + list(poly.interiors):
        pts = list(ring.coords)[:-1]
        if ring.is_ccw != (ring is poly.exterior):
            pts = pts[::-1]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            bm.faces.new((vt(x0, y0, -ep / 2), vt(x1, y1, -ep / 2), vt(x1, y1, ep / 2), vt(x0, y0, ep / 2)))
    for f in bm.faces:
        zs = [v.co.z for v in f.verts]
        if max(zs) - min(zs) < 1e-9:
            haut = zs[0] > 0; f.normal_update()
            if (f.normal.z > 0) != haut:
                f.normal_flip()
            f.material_index = 0 if haut else 2
        else:
            f.material_index = 1
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me); COL.objects.link(o)
    return o


def glyphes(k_=20):
    """Médaillon « sb » et logotype en masques binaires (mêmes sources que les impressions)."""
    med = Image.open(TEX / "etui_dessus_mask.png").convert("L"); w_, h_ = med.size
    sb = med.crop((w_ // 2 - 130, h_ // 2 - 125, w_ // 2 + 70, h_ // 2 + 125)).point(lambda v: 255 if v > 128 else 0)
    sb = sb.crop(sb.getbbox())
    lg = Image.open(TEX / "_logo_crop.png").convert("L").point(lambda v: 255 if v > 128 else 0); lg = lg.crop(lg.getbbox())
    return sb, lg


def mat_tranche_absorbant():
    """Tranche carton sous-bock (pâte absorbante) : blanc cassé grisé, fibreux, très mat."""
    m, nt, p = nodes_principled("Mat – Tranche carton sous-bock absorbant")
    p.inputs["Roughness"].default_value = 1.0; p.inputs["Specular IOR Level"].default_value = 0.15
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6000; nz.inputs["Detail"].default_value = 15
    nz.inputs["Distortion"].default_value = 2.0; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = hexc("#CFC8B6"); cr.color_ramp.elements[1].color = hexc("#EEE9DC")
    cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[1].position = 0.65
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.9; bp.inputs["Distance"].default_value = 0.00008
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    return m


def mat_liege(name, c0, c1, grain=2500, relief=None):
    """Liège aggloméré moulé : granulés (voronoï) + bruit fin, mat ; fond du débossage plus foncé (pressage à chaud)."""
    m, nt, p = nodes_principled(name); p.inputs["Roughness"].default_value = 0.88; p.inputs["Specular IOR Level"].default_value = 0.2
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = grain / 3
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = grain; nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"]); nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], sp.inputs[0])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = 0.65
    nt.links.new(sp.outputs[0], mx.inputs[0]); nt.links.new(nz.outputs["Fac"], mx.inputs[2])
    mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = 0.7
    nt.links.new(mx.outputs[0], mm.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = hexc(c0); cr.color_ramp.elements[1].color = hexc(c1)
    cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[1].position = 0.72
    nt.links.new(mm.outputs[0], cr.inputs["Fac"]); sortie = cr.outputs["Color"]
    if relief:  # assombrit le fond du débossage
        mp = nt.nodes.new("ShaderNodeMapping"); k = 1000.0 / 90; mp.inputs["Scale"].default_value = (k, k, 1)
        mp.inputs["Location"].default_value = (0.5, 0.5, 0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        t = img(nt, str(relief), non_color=True); t.extension = "EXTEND"; nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        rp = nt.nodes.new("ShaderNodeMapRange"); rp.inputs["From Min"].default_value = 0.47; rp.inputs["From Max"].default_value = 0.25
        nt.links.new(t.outputs["Color"], rp.inputs["Value"])
        mi = nt.nodes.new("ShaderNodeMix"); mi.data_type = "RGBA"; mi.blend_type = "MULTIPLY"
        nt.links.new(rp.outputs["Result"], mi.inputs["Factor"]); nt.links.new(sortie, mi.inputs[6])
        mi.inputs[7].default_value = hexc("#8C6C55"); sortie = mi.outputs[2]
    nt.links.new(sortie, p.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.0003
    nt.links.new(mm.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    return m


# ───────────────────────── studio ─────────────────────────
sol_m = mat_simple("Mat – Fond", "#ECE8DF", 0.9)
bpy.ops.mesh.primitive_plane_add(size=3.0); sol = bpy.context.object; sol.name = "Sol"; sol.data.materials.append(sol_m)
w = bpy.data.worlds.new("Monde"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = hexc("#EFEBE3"); w.node_tree.nodes["Background"].inputs[1].default_value = 0.3


def lampe(nom, loc, cible, energie, taille):
    L_ = bpy.data.lights.new(nom, "AREA"); L_.energy = energie; L_.size = taille
    o = bpy.data.objects.new(nom, L_); COL.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(cible) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


cam_d = bpy.data.cameras.new("Caméra"); cam = bpy.data.objects.new("Caméra", cam_d); COL.objects.link(cam); sc.camera = cam


def viser(loc, cible, focale):
    cam.location = loc; cam_d.lens = focale
    cam.rotation_euler = (Vector(cible) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


if MODE == "papier":
    EP = 1.2
    faces = [f"coaster_sousbock_{i}.png" for i in (1, 2, 3, 4)]
    m_tr = mat_tranche_absorbant()
    paires = ((0, 1), (2, 3), (1, 0), (3, 2))  # (recto, verso) de chaque coaster, comme dans le coffret
    for k, (r_, v_) in enumerate(paires):
        for rang, (dessus, dessous) in enumerate(((r_, v_), (v_, r_))):  # rang 0 : recto visible ; rang 1 : retourné
            o = plaque(f"Coaster sous-bock {k + 1} – {'recto' if rang == 0 else 'verso'}", FEST_CO, EP,
                       (mat_imprime_obj(f"Mat – {k}{rang} dessus", faces[dessus], 80), m_tr,
                        mat_imprime_obj(f"Mat – {k}{rang} dessous", faces[dessous], 80, miroir=True)))
            o.location = V(-138 + k * 92, 47 - rang * 94, EP / 2 + 0.01)
            o.rotation_euler = (0, 0, math.radians(random.uniform(-6, 6)))
    lampe("Clé", (-0.55, -0.45, 0.6), (0, 0, 0), 20, 0.9)
    lampe("Remplissage", (0.6, -0.3, 0.5), (0, 0, 0), 6, 1.2)
    lampe("Contre", (0.1, 0.8, 0.35), (0, 0, 0), 12, 0.8)
    viser((0.0, -0.45, 0.21), (0, 0.0, -0.01), 40)
    cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 0.45; cam_d.dof.aperture_fstop = 8
    nom = "v11-coasters-sous-bock-imprimes-recto-verso-perspective"
else:
    # version premium moulée : festons arrondis (fermeture r 2,5), bord relevé, logo débossé
    EP = 5.0; RIM, DEB = 0.5, 0.7  # mm (hypothèses)
    forme = FEST_CO.buffer(2.5, quad_segs=16).buffer(-2.5, quad_segs=16).buffer(-0.6, quad_segs=16).buffer(0.6, quad_segs=16)
    k_ = 20; N = 90 * k_
    sb, lg = glyphes()

    def px(g, dx=0):
        return [((x + 45) * k_, (45 - y) * k_) for x, y in g.exterior.coords]

    def carte_hauteur(i, motif):
        """Carte de relief 90 × 90 mm : 0,5 = surface ; anneau relevé + motif creusé, arêtes adoucies (moulage)."""
        f = TEX / f"coaster_moule_relief_{i}.png"
        anneau = Image.new("L", (N, N), 0); d = ImageDraw.Draw(anneau)
        d.polygon(px(forme.buffer(-1.6)), fill=255); d.polygon(px(forme.buffer(-4.4)), fill=0)
        anneau = anneau.filter(ImageFilter.GaussianBlur(14))
        creux = Image.new("L", (N, N), 0)
        if motif == "sb":
            hh = 22 * k_; m_ = sb.resize((int(sb.width * hh / sb.height), hh))
        else:
            ww = 50 * k_; m_ = lg.resize((ww, int(lg.height * ww / lg.width)))
        creux.paste(m_, (N // 2 - m_.width // 2, N // 2 - m_.height // 2), m_)
        if motif == "sb":  # filet circulaire autour du médaillon, comme sur le dessous bouteille
            ImageDraw.Draw(creux).ellipse((N // 2 - 15 * k_, N // 2 - 15 * k_, N // 2 + 15 * k_, N // 2 + 15 * k_), outline=255, width=int(0.5 * k_))
        creux = creux.filter(ImageFilter.GaussianBlur(3))
        import numpy as np
        h = 0.5 + 0.5 * (np.asarray(anneau, float) / 255) * (RIM / max(RIM, DEB)) - 0.5 * (np.asarray(creux, float) / 255) * (DEB / max(RIM, DEB))
        Image.fromarray(np.clip(h * 255, 0, 255).astype("uint8")).save(f)
        return f

    def mat_fibre(nom, coul):
        m, nt, p = nodes_principled(nom)
        p.inputs["Roughness"].default_value = 0.9; p.inputs["Specular IOR Level"].default_value = 0.2
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900; nz.inputs["Detail"].default_value = 10
        rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[1].position = 0.7
        c0, c1 = coul
        rp.color_ramp.elements[0].color = hexc(c0); rp.color_ramp.elements[1].color = hexc(c1)
        nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], p.inputs["Base Color"])
        fib = nt.nodes.new("ShaderNodeTexWave"); fib.inputs["Scale"].default_value = 2500; fib.inputs["Distortion"].default_value = 30
        fib.inputs["Detail"].default_value = 8
        nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 4000
        mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "ADD"
        nt.links.new(fib.outputs["Fac"], mx.inputs[0]); nt.links.new(nz2.outputs["Fac"], mx.inputs[1])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.00006
        nt.links.new(mx.outputs["Value"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
        return m

    variantes = (("sb", None), ("logo", None), ("logo", None), ("sb", None))
    pos = ((-62, 44, 8), (40, 52, -14), (-40, -50, 22), (64, -40, -4))
    for i, ((motif, coul), (x, y, rz)) in enumerate(zip(variantes, pos)):
        rel = carte_hauteur(i + 1, motif)
        m_ = mat_liege(f"Mat – Liège moulé {i + 1}", "#6A4123", "#B88A5C", grain=4200, relief=rel)
        o = plaque(f"Coaster moulé {i + 1}", forme, EP, (m_, m_, m_))
        bv = o.modifiers.new("Arrondi", "BEVEL"); bv.width = 1.4 * S; bv.segments = 6; bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(40)
        rm = o.modifiers.new("Remesh", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = 0.22 * S
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
        me.materials.clear(); me.materials.append(m_)
        vg = o.vertex_groups.new(name="dessus")
        vg.add([v.index for v in me.vertices if v.co.z > (EP / 2 - 0.05) * S], 1.0, "REPLACE")
        tx = bpy.data.textures.new(f"Relief {i + 1}", "IMAGE"); tx.image = bpy.data.images.load(str(rel), check_existing=True)
        tx.extension = "EXTEND"; tx.image.colorspace_settings.name = "Non-Color"
        ds = o.modifiers.new("Relief", "DISPLACE"); ds.texture = tx; ds.texture_coords = "LOCAL"; ds.direction = "Z"
        ds.mid_level = 0.5; ds.strength = 2 * max(RIM, DEB) * S; ds.vertex_group = "dessus"
        # coordonnées LOCAL : texture [-1, 1] → 2 m ; on remet à l'échelle 90 mm via un vide de mapping
        ds.texture_coords = "OBJECT"
        e = bpy.data.objects.new(f"Repère relief {i + 1}", None); COL.objects.link(e); e.parent = o
        e.scale = (0.045, 0.045, 1)  # demi-côté 45 mm
        ds.texture_coords_object = e
        for f in me.polygons:
            f.use_smooth = True
        o.location = V(x, y, EP / 2 + 0.01); o.rotation_euler = (0, 0, math.radians(rz))
    lampe("Rasante", (-0.75, 0.35, 0.28), (0, 0, 0), 42, 0.5)
    lampe("Remplissage", (0.6, -0.5, 0.8), (0, 0, 0), 12, 1.2)
    lampe("Contre", (0.3, 0.8, 0.5), (0, 0, 0), 10, 0.8)
    viser((0.0, -0.36, 0.46), (0, 0.004, 0), 55)
    cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 0.585; cam_d.dof.aperture_fstop = 11
    nom = "v12-coasters-premium-liege-moule-logo-deboss"

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = (2560, 1440) if HD else (1280, 720)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.filepath = str(OUT / f"secret-beautanic-coffret-v5-{nom}-{'hd' if HD else 'lowres'}-15-12-2026.png")
bpy.ops.render.render(write_still=True)
print("RENDU", sc.render.filepath)
