"""Secret Beautanic · coffrets premium A/B/C · calages simplifiés (bpy 5.x).
Remplace les calages A (carton découpé), B (EVA en strates) et C (carton moulé, trop cher) par les calages
simplifiés générés par 02_scene.py en mode kit, aux cotes intérieures de chaque boîte :
  A tiroir 340 × 337 int. → kit carton fond 335 · B base 344 × 344 int. → kit EVA fond 342 · C 344 × 344 int. → kit carton fond 342
Usage : python 03_premium.py <scène ABC .blend> <dossier kits (kit-A/B/C.blend)> <sortie> [samples] [échelle %]
Stade : présentation client (principe d'ouverture). env SB_PREM_ROT (°, défaut 0), SB_HD=1.
"""
import sys, math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SRC, KITS, OUT = Path(argv[0]), Path(argv[1]), Path(argv[2])
SAMPLES = int(argv[3]) if len(argv) > 3 else 48
ECH = int(argv[4]) if len(argv) > 4 else 50
OUT.mkdir(parents=True, exist_ok=True)
S = 0.001
import os
ROT = math.radians(float(os.environ.get("SB_PREM_ROT", "0")))  # rotation du kit (rév. 3 : 90° ; rév. 4 : 0°, tourné de 90°)
HD = os.environ.get("SB_HD") == "1"
FOND = 3.0 - 1.7  # dessus du fond de boîte à 3 mm ; le kit a son fond de calage à 1,7 mm de son origine

bpy.ops.wm.open_mainfile(filepath=str(SRC))
COFFRETS = {  # scène ouverte, collection des anciennes instances, objet repère, kit, nom de fichier
    "A": ("A · Coffret ouvert", "A · Contenu (instances)", "A – Tiroir carton rigide crème", "carton", "tiroir-ouvert"),
    "B": ("B · Coffret ouvert", "B · Contenu (instances)", "B – Base carton rigide vert P567C", "EVA", "couvercle-ouvert"),
    "C": ("C · Coffret ouvert", "C · Contenu (instances)", "C – Fond + parois, carton habillé (une pièce, plan client)", "carton", "rabat-ouvert"),
}
for k, (sn, col_old, repere, mat, vue) in COFFRETS.items():
    sc = bpy.data.scenes[sn]
    for o in bpy.data.collections[col_old].objects:  # anciens calage + contenu masqués (pas supprimés)
        o.hide_render = True; o.hide_viewport = True
    with bpy.data.libraries.load(str(KITS / f"kit-{k}.blend"), link=False) as (src, dst):
        dst.collections = [n for n in src.collections if n.startswith("Kit calage simplifié")]
    kit = dst.collections[0]
    kit.name = f"{k} · {kit.name}"
    inst = bpy.data.objects.new(f"{k} · inst calage simplifié {mat}", None)
    inst.instance_type = "COLLECTION"; inst.instance_collection = kit
    sc.collection.objects.link(inst)
    # rév. 4 : éléments tournés de 90° par rapport à la rév. 3 (Rz(+90°), bouteille devant), étiquette en haut. Le tiroir A est placé par son
    # pivot au moment du rendu : le kit suit le pivot (repère du fond du tiroir), comme les anciennes instances.
    piv = bpy.data.objects[repere].parent
    if piv:
        inst.parent = piv; inst.matrix_parent_inverse = Matrix.Identity(4)
    inst.matrix_basis = Matrix.Translation(Vector((0, 0, FOND * S))) @ Matrix.Rotation(ROT, 4, "Z")
    r = sc.render
    sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    r.resolution_percentage = ECH; r.image_settings.file_format = "PNG"
    r.filepath = str(OUT / f"secret-beautanic-coffret-premium-{k}-{vue}-calage-simplifie-{mat}-{'hd' if HD else 'lowres'}-15-12-2026.png")
    bpy.context.window.scene = sc
    bpy.ops.render.render(write_still=True, scene=sc.name)
    print("RENDU", r.filepath)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "secret-beautanic-coffrets-premium-calages-simplifies-15-12-2026.blend"), compress=True)
