# Secret Beautanic · variante éco Packly (configuration du 14 déc. 2026)

Stade : exploration / support de devis. Pas de prix ici (règle C:LYNK : chiffres dans BILLING:LYNK ou l'artifact Costing).
Packly : cotes saisies = **mesures internes**. Feuille d'impression max 725 × 1020 mm.

| Pièce | Modèle Packly | Matériau | Int. a × b × h (mm) | Ext. estimé (mm) | Impression |
|---|---|---|---|---|---|
| Étui | Boîte linéaire · pattes opposées inversées | SBS blanc 400 (0,485) | 347 × 147 × 349 | ≈ 348 × 148 × 350 | CMJN, vernis mat, logo crème + **vernis sélectif en relief** (monogramme festonné, filet de cadre, logotype) — conforme au gabarit AO « vernis sélectif ou embossage » |
| Plateau (tiroir) | Plateau sans points de collage · 2 pattes emboîtables | Cannelure E + SBS (~1,7) | 340 × 340 × 142 | ≈ 343 × 343 × 144 | CMJN, sans finition spéciale (AO : intérieur « print offset sans amélioration ») · couleur à arbitrer : sauge (rendu v4) ou 567 (gabarit AO) |
| Rehausse | Calage découpe interne (sans découpe) | Cannelure E + SBS | 335 × 335 × 36 | ≈ 338 × 338 × 38 | Non |
| Calage | Calage découpe interne · `decoupe_calage_335.dxf` | Cannelure E + SBS | 335 × 335 × 50 | ≈ 338 × 338 × 52 | CMJN crème |

Jeux estimés : plateau / étui ≈ 1,8 mm par côté, ≈ 3 mm en hauteur, ≈ 5 mm en profondeur (tirette ruban).
Empilement : rehausse ≈ 37,7 → bouteille 37,7–135,9 → dessus calage ≈ 89,4 (axe bouteille 86,8) → contenu + soie + leaflet ≈ 140 ≤ 142.

Découpe calage (`decoupe_calage.py`) : 3 trous — bouteille 100,2 × 312 (enveloppe, à remplacer par la silhouette du plan client), dessous Ø 102 + 2 encoches doigt, fleur 102 × 252. Ponts 7,7 mm. Leaflet posé sur le calage sous le papier de soie (pas de place pour un 4e trou : ponts < 5 mm).

À valider sur échantillon (1–3 kits, livraison adresse FR) : rigidité étui SBS 400, tenue du rabat avec la bouteille, cassure des plis sur aplat 567, coulissement, tranche cannelure du plateau à l'ouverture.
