# Secret Beautanic · Launch Kit · couche de réalisme IA sur les rendus HD · transfert ChatGPT

Stade : présentation client. Les images retouchées par IA restent des visuels d'ambiance, **jamais un fichier de prod**.
Source : rendus Blender HD du 15-12-2026, dans ce dossier (2560 × 1440 pour l'abordable, 75 % de la définition de la scène pour le premium).

## Méthode (à respecter pour chaque image)

1. **Toujours repartir du rendu Blender d'origine**, jamais d'une image déjà retouchée : sinon la dérive se cumule.
2. **Une intention par passe.** Passe 1 : le réalisme des matières (papier, carton, soie, ruban). Passe 2, si besoin : la lumière et l'ambiance. Chaque passe repart de l'original.
3. Prompt court, en anglais. D'abord ce qui ne bouge pas, puis uniquement ce qui change.
4. **Contrôle après chaque génération**, en superposition ou en bascule A/B avec l'original :
   - cadrage ;
   - contours de la boîte ;
   - logotype « SECRET BEAUTANIC » et monogramme « sb » (forme, position, taille) ;
   - texte du livret ;
   - nombre d'éléments : 1 bouteille, 1 dessous céramique, 4 coasters, 1 brin de bleuet à 3 têtes, 1 livret, 1 ruban ;
   - couleurs : vert 567, crème.
5. L'IA altère souvent les logos et les petits textes. En cas de doute, **recoller le logo / le texte de l'original** sur le résultat (Photoshop, calque masqué).
6. Aucun prix, aucun nom de fournisseur ni de marque tierce dans les visuels.

## Prompt commun (préfixe de conservation, à coller en tête de chaque prompt)

> Keep the exact same image: same camera angle, framing, perspective, box shapes and proportions, same objects and their positions, same printed logos, monogram and texts, same colors (dark green 567, cream). Do not add, remove or move anything.

## Prompt négatif commun (si l'outil le permet)

> changed framing, changed perspective, distorted box, rounded corners, extra objects, missing objects, extra flower heads, changed logo, changed text, misspelled text, new text, different bottle shape, different label, color shift, glossy plastic look, oversaturated, blur

## Points d'attention : ruban et papier de soie

**Ruban tirette.**
- Ruban satin crème de 25 mm. Collé à l'intérieur de la paroi, il passe par-dessus le chant supérieur et forme une boucle qui pend à l'extérieur. Il n'y a pas de fente.
- À obtenir :
  - satin fin et souple ;
  - reflet doux dans le sens de la longueur ;
  - léger bombé de la section, légère torsion de la boucle ;
  - petite ombre de contact sur le chant et sur la paroi.
- Le ruban reste au même endroit, même largeur, même longueur de boucle. Aucun nœud, aucune deuxième boucle, aucun texte imprimé.

**Papier de soie.**
- Papier de soie fin et translucide, crème, motif « sb » vert clair en répétition. Il est posé à la main sur le contenu.
- À obtenir :
  - petites froissures et plis cassés (pas des vagues molles) ;
  - légère translucidité : les formes du contenu se devinent dessous ;
  - bords fins, irréguliers, qui se soulèvent un peu ;
  - aspect papier, pas tissu.
- Le motif garde sa taille et sa couleur, et ne se déforme pas en texte. On ne découvre pas le contenu caché par la soie.

## Fiches par image

Pour chaque image : coller le **préfixe commun**, puis la ligne « Change only » de la fiche.

### A1 · `…v1-ferme-3-4-hd` : coffret fermé, 3/4 face
- Verrouillé :
  - caméra en 3/4 haute ;
  - boîte carrée fermée, centrée ;
  - dessus avec le monogramme « sb » dans un médaillon festonné et un filet crème ;
  - logotype « SECRET BEAUTANIC » sur la face avant gauche ;
  - fond studio gris clair.
- Change only : *Make the green printed board look like real matte coated paperboard: very fine paper grain, slightly softened edges and folds with a thin lighter edge, soft natural contact shadow on the floor.*

### A2 · `…v2-rabat-ouvert-tiroir-mi-sorti-…-hd` : rabat ouvert, tiroir à mi-course
- Verrouillé :
  - caméra en 3/4 depuis la droite ;
  - étui avec le rabat relevé, le tiroir à moitié sorti à droite ;
  - papier de soie visible dans le tiroir ;
  - ruban crème passant par-dessus le chant de la paroi droite, boucle pendante à l'extérieur.
- Change only : *Make the cream ribbon a real soft satin ribbon (subtle sheen along its length, natural slight curve) and the tissue paper real thin crinkled tissue. Matte paperboard texture on the box.*

### A3 · `…v3-tiroir-sorti-contenu-…-hd` : tiroir sorti, soie relevée, contenu visible
- Verrouillé :
  - vue plongeante ;
  - étui ouvert à gauche, tiroir à droite ;
  - bouteille couchée, col vers le haut de l'image, étiquette verte « SECRET BEAUTANIC » ;
  - dessous céramique vert et 4 coasters liège debout ;
  - livret A6 ;
  - brin de bleuet à 3 têtes bleues fixé par 2 passants blancs ;
  - soie relevée contre la paroi du fond ;
  - ruban côté droit.
- Change only : *Realistic materials: glass bottle with natural reflections, cork coasters with real cork grain, glossy ceramic, crinkled translucent tissue paper folded back against the far wall, soft satin ribbon. The flower stays a fabric artificial cornflower.*

### A4 · `…v4-detail-vernis-selectif-hd` : détail vernis sélectif
- Verrouillé :
  - gros plan du dessus ;
  - médaillon festonné et monogramme « sb » centrés, même taille ;
  - lumière rasante.
- Change only : *Show the selective gloss varnish on the monogram and scalloped frame as a subtle raised glossy layer catching the light, on matte green paperboard with fine paper grain.*
- Attention : le monogramme doit rester strictement identique. Le recoller depuis l'original si besoin.

### A6 · `…v6-gros-plan-encoches-passants-…-hd` : gros plan du calage
- Verrouillé :
  - bouteille en haut à gauche ;
  - livret ;
  - dessous céramique et coasters dans leurs encoches ;
  - bleuet et 2 passants ;
  - paroi avant et ruban à droite.
- Change only : *Realistic close-up materials: printed green sheet over foam with a fine paper texture, real cork grain on coasters, small realistic contact shadows in the slots, soft satin ribbon.*

### A7 · `…v7-tiroir-sorti-soie-posee-…-hd` : soie posée sur le contenu
- Verrouillé :
  - vue plongeante ;
  - étui fermé à gauche, tiroir ouvert à droite ;
  - soie couvrant tout le contenu, avec les reliefs du contenu dessous ;
  - ruban côté droit.
- Change only : *Turn the tissue paper into real thin translucent tissue: fine crinkles and small sharp creases, slightly lifted irregular edges, the shapes underneath softly visible. Keep the repeated green "sb" pattern exactly the same size.*
- C'est l'image la plus sensible : refuser tout résultat où la soie devient du tissu épais ou une housse.

### A8 · `…v8-gros-plan-fleur-…-hd` : gros plan du bleuet
- Verrouillé :
  - 3 têtes bleues, dont une grande en haut ;
  - tiges et feuilles fines ;
  - 2 passants blancs ;
  - coasters et céramique en haut à gauche ;
  - languette de ruban collée (floue) au premier plan à droite.
- Change only : *Make the cornflower look like a high-quality fabric artificial flower: soft fabric petals with fringed tips, dark centre, scaly grey-green bud base, thin green stems. Keep exactly three flower heads.*

### Premium (principe d'ouverture seulement : ne pas enrichir le contenu)

Pour les 3 coffrets premium, le contenu est tourné de 90° par rapport à la révision 3 : bouteille couchée, col vers le fond, étiquette face à l'observateur. Fleur ivoire et or. Le but de ces images est de montrer **comment la boîte s'ouvre** : la retouche porte sur les matières de la boîte, pas sur le contenu.

#### PA · `…premium-A-tiroir-ouvert-…-hd` : tiroir
- Verrouillé :
  - fourreau vert à gauche avec le médaillon « sb » et le logotype ;
  - tiroir vert d'eau sorti à droite, intérieur crème ;
  - tirette ruban sur le côté droit du tiroir.
- Change only : *Make the rigid board box look like real wrapped rigid board: matte paper wrap with fine grain, crisp wrapped edges, slight paper overlap at the corners, soft floor shadow.*

#### PB · `…premium-B-couvercle-ouvert-…-hd` : couvercle à charnière
- Verrouillé :
  - base verte ;
  - couvercle relevé à l'arrière, avec l'intérieur imprimé (cadre festonné, texte, monogramme) ;
  - ruban crème au couvercle et ruban de fermeture à l'avant ;
  - calage vert.
- Change only : *Real wrapped rigid board with matte paper texture, realistic hinge fold of the paper at the back, soft satin ribbons.*
- Attention : le texte imprimé dans le couvercle doit rester identique. Le recoller depuis l'original si besoin.

#### PC · `…premium-C-rabat-ouvert-…-hd` : rabat
- Verrouillé :
  - boîte verte, rabat relevé à l'arrière, avec l'intérieur imprimé ;
  - calage crème ;
  - logotype sur la face avant.
- Change only : *Real folded rigid board with matte paper texture, natural fold line of the flap, soft contact shadows.*

## Après retouche

- Ranger les sorties à côté des originaux, avec le suffixe `-retouche-ia-<passe>`. Les originaux restent intacts.
- Contrôle humain final, image par image, contre cette fiche : logos, textes, nombre d'éléments, couleurs.
