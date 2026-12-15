# Secret Beautanic · Coffret presse · v5 « abordable » · rendus 3D basse déf

15 déc. 2026 · Stade : **exploration / présentation client**. Ces rendus ne valident pas la fabrication.
Blender 5.0 (bpy), Cycles CPU, 1280 × 720 (vue 5 : 1000 × 1000), 48 échantillons + débruitage. Scripts : `01_textures.py` (textures) et `02_scene.py` (scène et rendu, paramétrée).
Base : rendus v4/v05 « The Drawer », note de reprise `design/REPRISE-SECRET-BEAUTANIC.md` et brief `design/BRIEF-CLAUDE-V5-DETAILS.md`.

## Révision 2 (15 déc., retours de Clément + brief `BRIEF-CLAUDE-V5-DETAILS.md`)
| | P1 · tout carton | P2 · calage EVA |
|---|---|---|
| Étui, plateau | SBS 400 · cannelure E, tranche cannelée visible | idem |
| Fond (dessus de rehausse) | **carton imprimé crème** | idem |
| Calage du haut | cannelure E 50 mm, dessus crème | **EVA 50 mm, une couche, noire** (teinte standard) + **feuille imprimée verte 0,5 mm posée dessus**, mêmes découpes |
| Bouteille | découpe en **pans droits** sur le contour réel, 1 mm de jeu | même découpe, à la forme |
| Dessous céramique Ø 100 + 4 coasters liège Ø 80 | **debout**, perpendiculaires au calage. Encoche pleine largeur dans le calage du haut + **encoche plus courte dans le fond** : le disque descend de 15 mm et repose sur les extrémités de l'encoche basse | **debout dans des encoches traversant la mousse**, posés sur le fond |
| Fleur ivoire et or | **posée sur le dessus du calage, sans trou**, fixée par ses 2 passants (plus de carte amovible) | **posée sur la feuille**, fixée par ses 2 passants |
| Livret A6 | à plat, **pincé par 2 fentes en arc** (R 22 aux 2 coins avant) dans le dessus du calage | idem, fentes dans la feuille |
| Tirette | ruban 25 mm passé en double dans une **fente 27 × 2 de la paroi avant**, les 2 extrémités **collées sur la face intérieure** (≈ 25 mm), la boucle dépasse à l'extérieur | idem |

Cotes des encoches P1 (hyp.) :
- dessous céramique : haut 102 × 13,5, bas 72,4 × 13,5 ;
- coasters : haut 82 × 3,8, bas 63,4 × 3,8, au pas de 10.

Ponts entre les encoches coasters : 6,2 mm.

Bouteille (modèle d'après plan), fleur (2 passants), soie motif B et livret repris de la scène de référence `Coffrets-ABC-ouverts-et-fermes.blend`.

## Vues rendues
1. Fermé 3/4 (commun, inchangé).
2. Rabat ouvert, tiroir mi-sorti, soie posée : plateau sauge et 567 (P1).
3. Tiroir sorti, soie relevée : P1 et P2 × plateau sauge et 567.
4. Détail du vernis sélectif (commun, inchangé).
5. Dessus du tiroir sans soie, contrôle des jeux : P1 et P2.
6. Gros plan sur les encoches, la fleur et le livret : P1 sauge, P2 567.

## Hypothèses et points à confirmer
- **Encoches P1 :**
  - le poids du dessous céramique repose sur 2 bords de carton de 1,7 mm dans le fond, à tester sur prototype ;
  - les ponts de 6,2 mm entre les coasters sont fragiles en cannelure E. Alternative : 2 encoches de 2 coasters.
- **Fleur P1 sur le calage :** elle dépasse d'environ 36 mm au-dessus du calage. La soie la recouvre. Il faut vérifier la hauteur libre sous le couvercle : 142 int. moins le dessus du calage ≈ 51 mm, c'est OK sur le papier.
- **EVA :** couleur à vérifier chez le fournisseur (noir en standard). La feuille imprimée verte se pose ou se colle sur la mousse. La tranche noire reste visible dans les découpes.
- **Hauteur P2 :** comme les disques reposent sur le fond, le haut du dessous céramique est à ≈ 139,4 mm du dessous du plateau. Il reste environ 4,6 mm sous le haut des parois (144) et environ 7 mm sous l'intérieur de l'étui. **C'est serré, mais ça passe.** Il faudra le vérifier avec la tolérance de la céramique et l'épaisseur de la soie. En P1, le haut est à ≈ 124,4 mm.
- **Tirette :** la fente dans la paroi en cannelure E est à 118 mm de haut, au-dessus du calage. Les extrémités collées restent visibles sous la soie. Option : un adhésif double face fort ou un rivet plat.
- **DXF :** pas encore mis à jour. On le fera après validation (calage haut, fond avec encoches basses, fentes livret).
- L'étiquette de la bouteille est l'habillage de présentation de la scène de référence, pas l'étiquette finale.
- Couleur sauge #64A391 (prise sur le rendu v05) ; vert clair client #319A82 à confirmer.

## Lancer un rendu
```
SB_SOURCE_BLEND=<…/Coffrets-ABC-Calages-2026-12-10/Coffrets-ABC-ouverts-et-fermes.blend> \
  python 02_scene.py <textures> <sortie> <vue 1-6> <sauge|567> <carton|eva> [samples]
```
Le dossier textures doit contenir `livret-p1.png` (extrait de la scène de référence). Sinon le script reprend `leaflet.png`.
