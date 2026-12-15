# Secret Beautanic · Coffret presse · v5 « abordable » · rendus 3D basse déf

15 déc. 2026 · Stade : **exploration / présentation client**. Ces rendus ne valident pas la fabrication.
Blender 5.0 (bpy), Cycles CPU, 1280 × 720, 48 échantillons + débruitage. Scripts : `01_textures.py` (textures) et `02_scene.py` (scène et rendu, paramétrée).
Base : rendus v4/v05 « The Drawer » (`design/3D/rendus-harmonises-v05/option-A-*`) et note de reprise `design/REPRISE-SECRET-BEAUTANIC.md`.

## Deux propositions simplifiées (base commune)
| | P1 · tout carton | P2 · calage EVA |
|---|---|---|
| Étui | SBS 400 (0,485), rabats rentrants aux 2 bouts, pattes opposées inversées, CMJN + vernis mat, vernis sélectif en relief | idem |
| Plateau | cannelure E ~1,7, 343 × 343 × 144 ext., tranche cannelée visible | idem |
| Rehausse | cannelure E, 338 × 338 × 38 ext. | idem |
| Calage supérieur | carton cannelure E 50 mm, dessus crème imprimé, découpe `decoupe_calage_335` | **mousse EVA 50 mm**, même implantation des 3 trous |
| Coasters liège Ø 80 | **debout** au pied de la bouteille, dans le trou bouteille allongé (tenus par la découpe + le fond de bouteille) | **à plat** sous le dessous de bouteille, réserve Ø 82 × 12 dans l'EVA |

## Vues rendues
1. Fermé 3/4 (dessus monogramme + face logotype), commun P1/P2.
2. Rabat ouvert, tiroir mi-sorti par la tirette, soie posée : plateau sauge et 567 (calage caché par la soie, P1 montré).
3. Tiroir sorti, soie relevée, contenu visible : P1 et P2 × plateau sauge et 567.
4. Détail du vernis sélectif sur le monogramme, lumière rasante (commun).

## Hypothèses (à confirmer)
- **Coasters P1 :** 4 coasters × 3 mm, soit une pile de 12 mm (même hypothèse que le 9 déc.). Le trou bouteille passe de **312 à 316 mm**. **Le DXF n'est pas encore mis à jour.** La pile tient entre la paroi du trou et le fond de la bouteille. Sans jeu en longueur, il faut vérifier la tolérance de hauteur de la bouteille (300 ± 1,8) et ajouter un film de protection entre le verre et le liège.
- **EVA P2 :** couleur vert foncé proche du 567 (le noir standard est moins cher). Densité et dureté à définir. Découpe à cœur en 50 mm, réserve coasters en 2 couches ou par fraisage, à demander au fournisseur.
- Couleur sauge = #64A391 (prise sur le rendu v05) ; vert clair client #319A82 à confirmer.
- Logotype extrait du patron AO (basse définition). Pour la haute déf, il faut le vectoriel client. Le médaillon vient du masque `detail-logo-HD-09-12-2026`.
- Coquelicot en papier crépon ivoire, cœur 567, tige sauge : forme et taille indicatives (~250 × 100).
- Dessous de bouteille Ø 100 × 12 en céramique 567 émaillée (le choix de la matière reste ouvert).
- Bouteille : profil approché d'après le plan client (Ø 96,5 × 300). Étiquette factice.
- Papier de soie : motif répété du monogramme, translucidité approchée.

## Fichiers
`design/3D/v5-abordable-15-12-2026/` : 8 PNG basse déf, les .blend des vues 3 (rendu à l'ouverture), les scripts et cette note.
