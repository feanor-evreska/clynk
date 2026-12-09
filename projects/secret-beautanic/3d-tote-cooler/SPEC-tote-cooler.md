# SB · Tote 6 bouteilles + cooler : spec 3D et cotes retenues

Session fille « 3D tote + cooler », 9 déc. 2026. Stade : **exploration**. Rendus 3D pas encore faits (Blender inaccessible depuis la session cloud).
Légende : [F] fait client (AO / CONTEXTE.md) · [C] calcul · [H] hypothèse à confirmer · [R] recommandation

## Données d'entrée
- [F] Bouteille Céleste Ø 96,5 ±1,7 → **Ø max 98,2** · H 300
- [F] 6 bouteilles debout en 3 × 2, cloisons ou non, fond rigide renforcé, ~10 kg portés
- [F] Cotes indicatives client ~320 × 215 × 310 mm · deck : 34 × 30 × 20 cm (H × l × P)

## Encombrement minimum [C]
| | Longueur (3 cases) | Largeur (2 cases) |
|---|---|---|
| Bouteilles nominales seules | 289,5 | 193 |
| Bouteilles à Ø max | 294,6 | 196,4 |
| + cloisons 3 mm (2 / 1) | 300,6 | 199,4 |
| + jeu 2,4 mm/côté (case 103) | **315 int.** | **210 int.** |
| + paroi jute enduite + doublure ~2,5 mm/côté [H] | **~320 ext.** | **~215 ext.** |

**Conclusion** : les cotes client 320 × 215 tiennent. Les cotes du deck **ne tiennent pas** : P 20 cm < 199,4 mm (largeur mini sans aucun jeu ni tissu) et l 30 cm < 300,6 mm (longueur mini sans jeu). → Corriger le deck en **32 × 21,5 × 31 cm (L × l × H)**.

## Cotes retenues (pour la session « Plans techniques »)
| Élément | Cote | Statut |
|---|---|---|
| Corps extérieur L × l × H | 320 × 215 × 310 | [C/H] |
| Utile intérieur L × l | 315 × 210 | [C] |
| Hauteur utile | 305 (bouteille 300 + 5) au-dessus du fond rigide | [H] |
| Case | 103 × 103,5 · entraxe 106 × 106,5 | [C] |
| Cloisons amovibles | croisillon 1 longue (315 × 200) + 2 courtes (210 × 200), ép. 3, encoches mi-hauteur | [H] matière : carton gris enduit ou PP alvéolaire 3 mm, gainé tissu |
| Hauteur cloisons | 200 (2/3 bouteille, sous l'épaule) | [R] |
| Fond rigide | plaque 314 × 209 × 3, PP/HDPE (résiste à l'humidité) ou carton gris 3 mm, gainé + fond cousu doublé | [H] |
| Anses | 2 × corde coton ronde Ø 12–14, hauteur dégagée ~200 (port main, pas épaule), ancrage cousu en X + renfort, descendant jusqu'au fond | [R] |
| Logo | 1 couleur, 2 faces grandes, zone ~200 × 150 centrée | [H] placeholder, pas de logo client dans le Dropbox |
| Charge | 6 × ~1,4–1,6 kg [H poids bouteille pleine] ≈ 9–10 kg + sac | test de charge à demander au fabricant |

## Variantes (inspiration client, design C:LYNK)
1. Jute naturelle enduite, biais crème #FBF9DF, anses coton vert foncé #00392C, logo vert foncé
2. Toile écrue, liseré contrasté vert foncé, anses coton écru, logo vert foncé
3. Toile écrue, anses cuir (ou simili/liège en option éco), logo vert foncé
(La base demandée = jute enduite intérieur + anses coton ; 2 et 3 restent des variantes.)

## Cooler : rentre-t-il dans le tote ? [C]
| Housse | Ép. paroi | Ø bouteille gainée (max) | Avec cloisons (case 103) | Sans cloisons (315 × 210) |
|---|---|---|---|---|
| Tricot fin | ~1,5 | 101,2 | passe, sans jeu (0,9 mm) → **non fiable** | passe |
| Néoprène 3 mm | 3 | 104,2 | **non** | **passe juste** : 3 × 104,2 = 312,6 ≤ 315 ; 2 × 104,2 = 208,4 ≤ 210 (néoprène compressible) |
| Gel / isotherme | 10–15 | 118–128 | **non** | **non** |

**Réponse claire** : avec cloisons, aucune housse ne rentre de façon fiable. Seul cas possible : **tote sans cloisons + housse néoprène ≤ 3 mm ou tricot**, les housses jouent alors le rôle de cloisons. Gel : jamais dans le tote → présenté séparément.
[R] Argument pour le deck : « cloisons amovibles : soit les cloisons, soit 6 bouteilles en housse néoprène ». À valider sur échantillon.

## Cooler : spec
- Housse ajustée Ø 98 int. (étirement), H ~200–230 (corps de bouteille, col libre), fond fermé
- Néoprène 3 mm noir ou vert foncé #00392C, logo crème #FBF9DF sérigraphie 1 couleur
- Option tricot (même couleurs, logo jacquard ou étiquette tissée), option gel (séparé du tote)

## Vues à produire (dès que Blender est accessible)
1. Tote 3/4 plein · 2. Tote 3/4 vide avec cloisons · 3. Dessus implantation 3 × 2 cotée · 4. Housse seule sur bouteille
Nom : `sb-tote-<variante>-<vue>-lowres-09-12-2026.png`, `.blend` unique `sb-launch-kit-tote-cooler.blend`, dans `/Projects/Secret-Beautanic/2027/Launch-Kit/design/3D/`.

## À confirmer
- Poids réel bouteille pleine et contenance (charge réelle)
- Épaisseur réelle jute enduite + doublure chez le fabricant (paroi 2,5 mm supposée)
- Matière cloisons et fond (carton vs PP), tenue à 10 kg
- Fichier logo client vectoriel (absent du Dropbox)
- Pantone du vert clair #319A82
- Housse : épaisseur néoprène retenue ; essai 6 bouteilles gainées dans le tote sans cloisons
