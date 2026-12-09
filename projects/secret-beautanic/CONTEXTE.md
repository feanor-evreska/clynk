# Secret Beautanic – Launch Kit · contexte commun (session mère)

Mis à jour : 9 déc. 2026 (session mère, Clément). Ce fichier est le socle partagé par toutes les sessions filles.
Aucun prix, montant ni marge ici (règle C:LYNK) : les chiffres vont dans BILLING:LYNK ou l'artifact Costing interne.

## Sources (vérifiées le 9 déc.)
- Cahier des charges client : Dropbox `/Projects/Secret-Beautanic/2027/Launch-Kit/assets/Artwork/202612_SB_Press Kit AO.pdf` (CONFIDENTIEL, NDA signée le 7 déc.)
- Notes d'appel : `assets/brief/2026-12-07_meeting_client-brief-call.md` · brief : `assets/brief/brief-summary.docx`
- Mockups IA (Dora) : `design/AI mockups/` (tote, sleeve, coquelicot, sureau + vigne)
- Deck : artifact « Secret Beautanic - Launch Kit - C:LYNK » https://claude.ai/artifact/JMQF8jwAkRxQyJ2YCrDv9S
- Costing interne : https://claude.ai/artifact/92uJGdwLhtq36JyBTTfCrh
- Monday : board 18443060702 · Slack : #secret-beautanic-launch-kit (C0CQAQ9FXTN)

## Faits client (AO + mail du 8 déc.)
- Coffret presse, 300 ex. (série test). Extérieur 350 × 350 × 150 mm, papier texturé mat, fermeture SANS aimant si possible, automontable si possible.
- Contenu : 1 bouteille « Céleste » Ø 96,5 (±1,7) × H 300 mm (« prévoir plus pour le moule »), dessous de bouteille Ø ~100 mm (proposition de production demandée), coasters liège + film de protection (sous le dessous de bouteille, Ø 80 mm d'après le deck), bouquet crochet / fil de fer / matière artisanale (~250 × 100 mm), leaflet 8 p. A6 105 × 148 mm papier texturé + vernis sélectif (logo, typo, contour frise bulle), papier de soie imprimé ~330 × 330 mm qui recouvre le contenu.
- Tote 6 bouteilles debout 3 × 2, cloisons ou non, fond rigide renforcé, ~10 kg portés, cotes indicatives ~320 × 215 × 310 mm. Inspirations : vert foncé biais crème, toile écrue liseré contrasté, toile écrue anses cuir.
- Cooler : housse ajustée à la bouteille, néoprène / tricot / gel à définir.
- Couleurs : vert foncé Pantone 567 C #00392C · vert clair Pantone à confirmer #319A82 · crème Pantone 9064 C #FBF9DF.
- Fabrication Europe uniquement (option Chine possible en variante de devis). 2 devis séparés avec options : (1) coffret + contenu, (2) tote + cooler. Délais de prod et livraison par option.
- Devis client attendus lun. 14 déc. 2026. Tout livré au plus tard le 1er mars 2027. Dîner de lancement jeu. 18 mars 2027. Pitch à 5 agences, pas de prototype attendu.

## Retours internes à intégrer (commentaires artifact + Slack, 9 déc.)
- Basil : ajouter des rendus 3D ; « no foam » pas réaliste → calage carton/pulpe à faire confirmer par le fournisseur, EVA en option ; le cercle du croquis coaster est trop grand ; fleurs : unique OU paire en option, pas seulement des paires ; page 28 = budget, pas timeline.
- Canan : croquis fermeture A (fourreau) — comment sort-on la bouteille ? à clarifier ; ne pas citer Alessi ni le Valais ; montrer des options de MATIÈRE pour le bouquet (papier, crochet…) ; papier ensemencé « à planter » pour le leaflet ; le cooler ne rentre pas dans le tote tel quel.

## Hypothèses de conception (à confirmer)
- Bouteille couchée (300 mm > 150 mm de hauteur). Intérieur utile estimé ~340 × 340 × 140 mm (carton gris 2–3 mm + papier).
- Implantation en 3 couloirs : bouteille / bouquet / dessous de bouteille + coasters ; leaflet posé sur le dessus sous le papier de soie (ou dans le couvercle).
- 2 fermetures à chiffrer : A fourreau coulissant, B couvercle à charnière + ruban.

## Arborescence de travail
| Session | Où | Rôle | Dépend de |
|---|---|---|---|
| Mère (cette session) | cloud | contexte, arbitrages, sourcing, suivi | — |
| SB · 3D coffret presse | poste local (Blender) | options A/B, calage, rendus basse déf | — |
| SB · 3D tote + cooler | poste local (Blender) | tote 3 × 2, housse | — |
| SB · Plans techniques de principe | poste local | TD devis A3 (skill clynk-technical-plans) | 3D |
| SB · Demandes de devis | cloud ou local | brouillons Infomaniak par lot | plans (PJ) |

## Fabricants français (recherche du 9 déc., à confirmer par devis)
[V] = lu sur une source ouverte · [E] = estimation
- Coffret rigide : Cartonnages BES, Grignan (26) — cartonnage recouvert, dorure, gaufrage, façonnage main, depuis 1927 [V annuaires ; site officiel non trouvé]. Piste n° 1. Prestige Packaging Industries [V fiche Usine Nouvelle] — peut-être surdimensionné pour 300 ex. [E].
- Calage pulpe : Ecofeutre, Le Sourn (56) [V presse] — outillage de moule probablement disproportionné pour 300 ex. [E] → calage carton du cartonnier en solution de base.
- Leaflet ensemencé : Papier Ensemencé, Paris [V site] — devis 24 h annoncé, MOQ à confirmer.
- Papier de soie : Créastyl, Roubaix (59) [V presse, Origine France Garantie] — soie imprimé 300 ex. non confirmé.
- Fleurs papier : ateliers artisanaux (Paris, Belgique) — capacité 300–600 pièces douteuse [E].
- France peu pertinente [E] : liège et céramique (Portugal / Italie), tote jute 6 bouteilles (FF Packaging, Pays-Bas [V]), housse cooler (PT / PL / NL).
