#!/usr/bin/env python3
"""Secret Beautanic – coffret presse 350 × 350 × 150 · modèle CAO paramétrique (build123d).

Stade : EXPLORATION / support de demande de devis. Pas un fichier de production.
- Les cotes viennent de parametres.json ([C] client, [H] hypothèse).
- La bouteille est une ENVELOPPE cylindrique max (Ø nominal + tolérance), pas sa forme réelle.
- Le calage est un volume plein « carton » : le cartonnier le traduira en calage plié/contrecollé.

Usage :
    pip install build123d
    python3 coffret.py                 # paramètres par défaut
    python3 coffret.py --set calage_H=80 --set carton_gris=3

Sorties dans ./sorties/ : STEP par option (assemblage), STL par pièce, SVG de vues, rapport.md.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from build123d import (
    Align, Axis, Box, Color, Compound, Cylinder, Location, Pos, Rot,
    ExportSVG, LineType, export_step, export_stl,
)

ICI = Path(__file__).resolve().parent
SORTIES = ICI / "sorties"
C = (Align.CENTER, Align.CENTER, Align.MIN)  # centré en XY, posé sur z = 0


# ---------------------------------------------------------------- paramètres
def charger(overrides: list[str]) -> dict:
    p = {k: v for k, v in json.loads((ICI / "parametres.json").read_text()).items() if not k.startswith("_")}
    for o in overrides:
        k, v = o.split("=", 1)
        if k not in p:
            raise SystemExit(f"Paramètre inconnu : {k}")
        p[k] = float(v)
    return p


def derives(p: dict) -> dict:
    d = {}
    d["paroi"] = p["carton_gris"] + 2 * p["papier_habillage"]          # carton habillé 2 faces
    d["bt_D"] = p["bouteille_D_nominal"] + p["bouteille_D_tol"]          # enveloppe max
    d["bt_L"] = p["bouteille_L"] + p["bouteille_L_marge"]
    d["empilement_disques"] = p["dessous_ep"] + p["coaster_nb"] * p["coaster_ep"]
    j = p["jeu_calage"]
    d["couloirs"] = {                                                     # largeur des alvéoles (axe X)
        "bouteille": d["bt_D"] + 2 * j,
        "bouquet": p["bouquet_l"] + 2 * j,
        "disques": p["dessous_D"] + 2 * j,
    }
    d["longueurs"] = {                                                    # longueur des alvéoles (axe Y)
        "bouteille": d["bt_L"] + 2 * j,
        "bouquet": p["bouquet_L"] + 2 * j,
        "disques": p["dessous_D"] + 2 * j,
    }
    d["profondeurs"] = {
        "bouteille": d["bt_D"] * p["bouteille_enfoncement"],
        "bouquet": p["bouquet_ep"],
        "disques": d["empilement_disques"],
    }
    return d


# ---------------------------------------------------------------- briques
def caisson(L, P, H, e, ouvert="haut"):
    """Boîte en carton d'épaisseur e. ouvert = 'haut' | 'avant' (face -Y) | 'bas'."""
    plein = Box(L, P, H, align=C)
    if ouvert == "haut":
        vide = Pos(0, 0, e) * Box(L - 2 * e, P - 2 * e, H, align=C)
    elif ouvert == "bas":
        vide = Pos(0, 0, -e) * Box(L - 2 * e, P - 2 * e, H, align=C)
    elif ouvert == "avant":
        vide = Pos(0, -e, e) * Box(L - 2 * e, P, H - 2 * e, align=C)
    else:
        raise ValueError(ouvert)
    return plein - vide


def calage(p, d, L_int, P_int):
    """Bloc de calage avec 3 couloirs (bouteille / bouquet / disques) et encoches doigts."""
    H = p["calage_H"]
    bloc = Box(L_int, P_int, H, align=C)
    larg = d["couloirs"]
    total = sum(larg.values())
    marge = (L_int - total) / 4                      # 4 bandes de carton : bord / cloison / cloison / bord
    if marge < p["carton_gris"]:
        raise SystemExit(f"Couloirs trop larges : marge {marge:.1f} mm < carton {p['carton_gris']} mm")
    x = -L_int / 2 + marge
    centres = {}
    for nom in ("bouteille", "bouquet", "disques"):
        centres[nom] = x + larg[nom] / 2
        x += larg[nom] + marge

    # alvéole bouteille : berceau demi-cylindre + dégagement rectangulaire au-dessus de l'axe
    r = larg["bouteille"] / 2
    zc = H - d["profondeurs"]["bouteille"] + d["bt_D"] / 2
    lb = d["longueurs"]["bouteille"]
    berceau = Pos(centres["bouteille"], 0, zc) * Rot(90, 0, 0) * Cylinder(r, lb)
    berceau += Pos(centres["bouteille"], 0, zc) * Box(2 * r, lb, H, align=C)
    bloc -= berceau

    # alvéoles bouquet et disques : poches droites
    for nom in ("bouquet", "disques"):
        prof = d["profondeurs"][nom]
        bloc -= Pos(centres[nom], 0, H - prof) * Box(larg[nom], d["longueurs"][nom], prof + 1, align=C)
    # alvéole disques ronde plutôt que carrée
    bloc += Pos(centres["disques"], 0, H - d["profondeurs"]["disques"]) * (
        Box(larg["disques"], larg["disques"], d["profondeurs"]["disques"], align=C)
        - Cylinder(larg["disques"] / 2, d["profondeurs"]["disques"], align=C)
    )

    # encoches de préhension (axe X, à mi-longueur de chaque alvéole)
    De = p["encoche_doigt_D"]
    for nom in ("bouteille", "bouquet", "disques"):
        w = larg[nom] + 2 * marge * 0.9
        bloc -= Pos(centres[nom], 0, H) * Rot(0, 90, 0) * Cylinder(De / 2, w)
    return bloc, centres, zc


def contenus(p, d, centres, zc, z0):
    """Enveloppes des contenus, pour vérifier les interférences et illustrer."""
    H = p["calage_H"]
    bt = Pos(centres["bouteille"], 0, z0 + zc) * Rot(90, 0, 0) * Cylinder(d["bt_D"] / 2, p["bouteille_L"])
    bq = Pos(centres["bouquet"], 0, z0 + H - d["profondeurs"]["bouquet"]) * Box(
        p["bouquet_l"], p["bouquet_L"], p["bouquet_ep"], align=C)
    zd = z0 + H - d["profondeurs"]["disques"]
    cst = Pos(centres["disques"], 0, zd) * Cylinder(p["coaster_D"] / 2, p["coaster_nb"] * p["coaster_ep"], align=C)
    dss = Pos(centres["disques"], 0, zd + p["coaster_nb"] * p["coaster_ep"]) * Cylinder(
        p["dessous_D"] / 2, p["dessous_ep"], align=C)
    haut_contenu = max(z0 + zc + d["bt_D"] / 2, z0 + H)
    lf = Pos(0, 0, haut_contenu + p["soie_ep"]) * Box(p["leaflet_l"], p["leaflet_L"], p["leaflet_ep"], align=C)
    return {"bouteille": bt, "bouquet": bq, "coasters": cst, "dessous": dss, "leaflet": lf}, haut_contenu


# ---------------------------------------------------------------- options
def option_A(p, d):
    """Fourreau fermé au fond + tiroir à tirette ruban. Bouteille dans l'axe du tiroir."""
    L, P, H, e, j = p["coffret_ext_L"], p["coffret_ext_P"], p["coffret_ext_H"], d["paroi"], p["jeu_coulissant"]
    fourreau = caisson(L, P, H, e, ouvert="avant")
    tL, tP, tH = L - 2 * e - 2 * j, P - e - j, H - 2 * e - 2 * j
    tiroir = caisson(tL, tP, tH, e, ouvert="haut")
    # fente de tirette ruban dans la façade
    tiroir -= Pos(0, -tP / 2, tH * 0.6) * Box(p["A_tirette_l"], 3 * e, p["A_tirette_h"])
    z_tiroir = e + j
    y_tiroir = -(e + j) / 2                          # façade du tiroir affleurante à l'avant du fourreau
    L_int, P_int = tL - 2 * e, tP - 2 * e
    cal, centres, zc = calage(p, d, L_int, P_int)
    z_cal = z_tiroir + e
    items, haut = contenus(p, d, centres, zc, z_cal)
    plafond = H - e                                  # dessous du fourreau
    pieces = {
        "fourreau": fourreau,
        "tiroir": Pos(0, y_tiroir, z_tiroir) * tiroir,
        "calage": Pos(0, y_tiroir, z_cal) * cal,
        **{k: Pos(0, y_tiroir, 0) * v for k, v in items.items()},
    }
    cotes = {"tiroir ext (L × P × H)": (tL, tP, tH), "intérieur utile (L × P)": (L_int, P_int),
             "hauteur sous plafond": plafond - z_cal}
    return pieces, cotes, plafond, haut, L_int, P_int


def option_B(p, d):
    """Fond + couvercle à charnière (dos papier/toile) + ruban. Bouteille dans l'axe Y."""
    L, P, H, e = p["coffret_ext_L"], p["coffret_ext_P"], p["coffret_ext_H"], d["paroi"]
    hc = p["B_hauteur_couvercle"]
    fond = caisson(L, P, H - hc, e, ouvert="haut")
    couvercle = Pos(0, 0, H - hc) * caisson(L, P, hc, e, ouvert="bas")
    L_int, P_int = L - 2 * e, P - 2 * e
    cal, centres, zc = calage(p, d, L_int, P_int)
    items, haut = contenus(p, d, centres, zc, e)
    plafond = H - e
    pieces = {"fond": fond, "couvercle": couvercle, "calage": Pos(0, 0, e) * cal, **items}
    cotes = {"fond ext H": H - hc, "couvercle ext H": hc, "intérieur utile (L × P)": (L_int, P_int),
             "hauteur sous plafond": plafond - e}
    return pieces, cotes, plafond, haut, L_int, P_int


# ---------------------------------------------------------------- contrôles
def controles(p, d, pieces, plafond, haut, L_int, P_int):
    res = []
    def ok(nom, cond, detail):
        res.append(("OK" if cond else "NON", nom, detail))
    ok("Bouteille couchée tient en longueur", d["longueurs"]["bouteille"] <= P_int,
       f"alvéole {d['longueurs']['bouteille']:.1f} ≤ intérieur {P_int:.1f} (reste {P_int - d['longueurs']['bouteille']:.1f})")
    ok("3 couloirs tiennent en largeur", sum(d["couloirs"].values()) + 4 * p["carton_gris"] <= L_int,
       f"{sum(d['couloirs'].values()):.1f} + cloisons ≤ {L_int:.1f}")
    pile = haut + p["soie_ep"] + p["leaflet_ep"] + p["soie_ep"]
    ok("Hauteur : contenu + soie + leaflet sous le plafond", pile <= plafond,
       f"{pile:.1f} ≤ {plafond:.1f} (marge {plafond - pile:.1f})")
    ok("Calage non débouché sous la bouteille", d["profondeurs"]["bouteille"] < p["calage_H"],
       f"berceau {d['profondeurs']['bouteille']:.1f} < calage {p['calage_H']}")
    # interférences volumiques entre contenus et parois / calage
    durs = [k for k in pieces if k in ("fourreau", "tiroir", "fond", "couvercle", "calage")]
    mous = [k for k in pieces if k not in durs]
    for m in mous:
        for h in durs:
            v = (pieces[m] & pieces[h]).volume
            if v > 1.0:
                res.append(("NON", f"Interférence {m} / {h}", f"{v/1000:.1f} cm³"))
    if not any(r[1].startswith("Interférence") for r in res):
        res.append(("OK", "Aucune interférence contenus / carton", "intersection volumique < 1 mm³"))
    return res


# ---------------------------------------------------------------- sorties
COULEURS = {"fourreau": "#00392C", "tiroir": "#FBF9DF", "fond": "#00392C", "couvercle": "#319A82",
            "calage": "#C8B89A", "bouteille": "#9FC9D9", "bouquet": "#E8A0A0", "coasters": "#B5895B",
            "dessous": "#EEEEEE", "leaflet": "#FFFFFF"}


def svg_vue(pieces, chemin, vue):
    origines = {"iso": (1200, -1500, 1100), "dessus": (0, 0, 2000), "face": (0, -2000, 75), "cote": (2000, 0, 75)}
    hauts = {"iso": (0, 0, 1), "dessus": (0, 1, 0), "face": (0, 0, 1), "cote": (0, 0, 1)}
    comp = Compound(list(pieces.values()))
    vis, cach = comp.project_to_viewport(origines[vue], viewport_up=hauts[vue])
    bb = Compound(vis + cach).bounding_box()
    taille = max(bb.size.X, bb.size.Y)
    svg = ExportSVG(scale=180 / taille, margin=5)
    svg.add_layer("visible", line_weight=0.3)
    svg.add_layer("cache", line_color=(150, 150, 150), line_type=LineType.ISO_DOT, line_weight=0.15)
    svg.add_shape(vis, layer="visible")
    svg.add_shape(cach, layer="cache")
    svg.write(str(chemin))


def exporter(nom, pieces):
    dossier = SORTIES / nom
    dossier.mkdir(parents=True, exist_ok=True)
    enfants = []
    for k, v in pieces.items():
        v.label = k
        v.color = Color(COULEURS.get(k, "#888888"))
        enfants.append(v)
        export_stl(v, str(dossier / f"{k}.stl"))
    export_step(Compound(children=enfants, label=nom), str(dossier / f"{nom}.step"))
    for vue in ("iso", "dessus", "face"):
        svg_vue(pieces, dossier / f"vue_{vue}.svg", vue)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", action="append", default=[], help="paramètre=valeur")
    args = ap.parse_args()
    p = charger(args.set)
    d = derives(p)
    lignes = ["# Secret Beautanic – coffret presse · rapport CAO paramétrique", "",
              "Stade : **exploration / support de devis**. Bouteille = enveloppe cylindrique max. "
              "Calage = volume plein à traduire en carton plié par le cartonnier.", "",
              f"Paramètres modifiés : {', '.join(args.set) or 'aucun'}", "",
              f"- Paroi habillée : {d['paroi']:.1f} mm · Enveloppe bouteille : Ø {d['bt_D']:.1f} × {d['bt_L']:.0f} mm",
              f"- Couloirs (X) : " + " / ".join(f"{k} {v:.1f}" for k, v in d["couloirs"].items()) + " mm",
              f"- Empilement dessous + coasters : {d['empilement_disques']:.0f} mm", ""]
    for nom, fn, titre in (("option_A_fourreau", option_A, "Option A – fourreau + tiroir à tirette"),
                           ("option_B_charniere", option_B, "Option B – couvercle à charnière + ruban")):
        pieces, cotes, plafond, haut, L_int, P_int = fn(p, d)
        exporter(nom, pieces)
        lignes += [f"## {titre}", "", "| Cote | Valeur (mm) |", "|---|---|"]
        for k, v in cotes.items():
            v = " × ".join(f"{x:.1f}" for x in v) if isinstance(v, tuple) else f"{v:.1f}"
            lignes.append(f"| {k} | {v} |")
        lignes += ["", "| Contrôle | Résultat | Détail |", "|---|---|---|"]
        for etat, c, det in controles(p, d, pieces, plafond, haut, L_int, P_int):
            lignes.append(f"| {c} | {etat} | {det} |")
        lignes += ["", f"Fichiers : `sorties/{nom}/` (STEP assemblage, STL par pièce, SVG iso/dessus/face)", ""]
    (SORTIES / "rapport.md").write_text("\n".join(lignes), encoding="utf-8")
    print("\n".join(lignes))


if __name__ == "__main__":
    main()
