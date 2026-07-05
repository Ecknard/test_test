# Lab 5 — Réponses aux questions de réflexion

## Exercice 1 — Feature Engineering

**1. Différence entre `Series.map(dict)` et `Series.apply(func)` pour encoder un code en libellé ?**

`map(dict)` effectue une substitution directe clé→valeur via un dictionnaire : l'opération est vectorisée et donc très rapide, mais elle reste limitée à une correspondance simple — toute valeur absente du dictionnaire retourne automatiquement `NaN`. `apply(func)`, à l'inverse, exécute une fonction Python sur chaque élément de la série : plus flexible (logique conditionnelle, nettoyage préalable, valeur par défaut), mais plus lent car il itère ligne par ligne. Dans notre cas, `apply()` est justifié parce que `niveau_diplome()` effectue un `.strip()` sur le code avant la correspondance et renvoie `'INCONNU'` en cas d'absence — ce que `map()` seul ne peut pas gérer proprement.

**2. Pourquoi `np.where()` plutôt qu'une boucle `for` pour créer un indicateur binaire ?**

`np.where()` est entièrement vectorisé : la condition est évaluée sur l'ensemble du tableau NumPy en une seule passe (code C compilé), ce qui le rend plusieurs ordres de grandeur plus rapide qu'une boucle Python qui traite les lignes une à une. La syntaxe est également plus concise et reflète directement la logique mathématique de la condition.

**3. Rôle de `right=False` dans `pd.cut()` ?**

Par défaut, `pd.cut()` génère des intervalles fermés à droite `(a, b]`. L'option `right=False` inverse cette convention : les intervalles deviennent `[a, b)` — borne gauche incluse, borne droite exclue. Concrètement, un revenu exactement égal à 25 000 € sera classé dans la tranche `[25 000, 35 000)` soit **'25-35k'**, et non dans `'15-25k'`. Sans ce paramètre, les valeurs aux bornes peuvent se retrouver dans la mauvaise tranche.

**4. Quelle variable d'enrichissement supplémentaire serait pertinente ?**

Deux pistes intéressantes :
- **`IS_SENIOR`** : indicateur binaire (1 si AGE ≥ 50, sinon 0) pour quantifier l'effet de l'ancienneté sur les niveaux de rémunération.
- **`TRANCHE_AGE`** : découpage continu via `pd.cut()` en classes quinquennales ('18-25', '26-35', '36-45', '46-55', '56+') permettant des croisements fins avec le diplôme ou le secteur.

---

## Exercice 2 — One-Hot Encoding

**1. Combien de colonnes l'OHE de PCS génère-t-il, et pourquoi pas 4 ?**

Avec `drop_first=True`, l'OHE produit **3 colonnes** pour 4 modalités. La première catégorie (ici '6' = Ouvriers) est retirée et sert de **référence implicite** : si les 3 indicateurs valent 0 simultanément, on en déduit que le salarié est ouvrier. Conserver les 4 colonnes introduirait une **colinéarité parfaite** (leur somme vaut toujours 1), rendant la matrice de design singulière et donc non inversible en régression linéaire.

**2. Pourquoi les Ouvriers plutôt que les Cadres comme catégorie de référence ?**

Mathématiquement, le choix de la référence n'affecte pas les performances du modèle. En revanche, il conditionne l'**interprétabilité des coefficients** : chaque coefficient s'interprète comme un écart par rapport à la référence. Prendre les Ouvriers (catégorie la moins rémunérée) comme baseline permet de lire directement « telle PCS perçoit X € de plus que les Ouvriers », ce qui est plus naturel dans une étude sur les inégalités salariales que d'exprimer tout le monde en relatif aux Cadres.

**3. Que se passe-t-il si une nouvelle modalité PCS apparaît en production ?**

`pd.get_dummies()` ne génère de colonnes que pour les modalités effectivement présentes au moment de l'encodage. Une modalité inconnue en production sera soit ignorée (confondue avec la référence, ce qui fausse les prédictions), soit provoquera une rupture si le pipeline exige un alignement strict des colonnes. C'est précisément pour cette raison que l'on fixe les catégories en amont avec `pd.Categorical(categories=[...])` : cela garantit un encodage **stable et reproductible**, et permet de router explicitement les valeurs inconnues vers une catégorie "Autre".

**4. L'OHE est-elle toujours adaptée pour les variables ordinales comme DIPLOME ou AGE ?**

Non. L'OHE traite les modalités comme purement nominales, sans ordre, ce qui fait perdre l'information hiérarchique naturelle de DIPLOME (un Bac+3 est "au-dessus" d'un CAP) ou d'AGE. Deux alternatives plus adaptées :
- **Encodage ordinal** : remplacer chaque modalité par un entier respectant l'ordre (1→7 pour DIPLOME).
- **Encodage par score** : attribuer une valeur numérique reflétant la hiérarchie, en conservant une seule colonne numérique interprétable.

---

## Exercice 3 — Variables dérivées métier

**1. Pourquoi `DELTA_INTRAGROUPE` est-il `NA` pour la première ligne de chaque groupe ?**

`groupby().diff()` calcule la différence entre une observation et la précédente **au sein du même groupe**. La première ligne d'un groupe n'a aucun prédécesseur : il n'y a rien à soustraire, pandas renvoie donc `NaN` (remplacé ici par la chaîne `"NA"` pour la lisibilité).

**2. Que se passerait-il sans le tri préalable avant `groupby().diff()` ?**

Sans tri, `diff()` calculerait l'écart entre des lignes consécutives **dans l'ordre d'apparition du DataFrame**, qui n'a aucune signification métier. On obtiendrait des variations arbitrairement positives ou négatives, sans lien avec la progression réelle des revenus au sein d'un groupe REG×PCS — rendant la variable totalement inutilisable pour l'analyse.

**3. Que signifie un `BONUS_APPARENT` négatif ?**

`BONUS_APPARENT = REVENU − (SALETP × VOLCOT)` mesure l'écart entre le revenu réellement perçu et le revenu théorique si le salarié avait travaillé exactement au prorata de son volume de cotisation. Un résultat négatif indique que le revenu observé est **inférieur** à cette estimation théorique. Cela peut traduire une période de chômage partiel, un changement de poste en cours d'année, ou une anomalie de déclaration.

**4. Quelle interaction supplémentaire serait analytiquement pertinente ?**

- **`INTERACTION_DIPLOME_SECTEUR`** : croiser le niveau de diplôme élevé (Bac+3 et plus) avec `IS_SECTEUR_PRIVE` pour mesurer si la prime au diplôme est plus marquée dans le privé que dans le public.
- **`REVENU × IS_TEMPS_PLEIN`** : isoler la composante de revenu strictement liée aux postes à temps complet, en excluant l'effet du temps partiel.

---

## Exercice 4 — Jointures hétérogènes

**1. Que se passe-t-il si un code REG est absent de `ref_seuils.csv` ?**

Après un `merge(..., how='left')`, les colonnes `seuil_bas` et `seuil_haut` sont simplement `NaN` pour les lignes orphelines (régions absentes du référentiel, typiquement des DOM-TOM ou codes non encore référencés). La ligne de données n'est pas supprimée — c'est précisément l'intérêt du `left join`.

**2. Pourquoi `how="left"` plutôt que `how="inner"` ?**

Un `inner join` ne conserve que les lignes dont la clé existe dans les **deux** tables, ce qui supprimerait silencieusement des salariés dont la région n'est pas dans le référentiel annexe — une perte de données non contrôlée et potentiellement biaisante. Le `left join` garantit qu'**aucune observation n'est perdue** lors d'un enrichissement : les données manquantes sont simplement signalées par des `NaN`, que l'on peut traiter explicitement par la suite.

**3. Quelle valeur prend `taux_chomage` si aucune région correspondante n'est trouvée ?**

`NaN` — valeur manquante standard de pandas, résultat d'un merge left sans correspondance dans `dim_region`.

**4. Quel avantage SQLite présente-t-il par rapport à un CSV pour stocker `dim_region` ?**

SQLite offre plusieurs avantages structurels qu'un fichier plat ne peut pas fournir : requêtage SQL natif (filtres, jointures, agrégations sans tout charger en mémoire), contraintes d'intégrité (clés primaires, types de données), mises à jour transactionnelles (`commit`/`rollback`), et surtout la capacité à stocker plusieurs versions historisées d'une dimension (SCD Type 2) dans une même table structurée. Un CSV est un instantané figé, sans logique de versionnement ni de contrôle d'accès concurrent.

---

## Exercice 5 — SCD Types 1, 2, 3

**1. Combien de versions pour la région '32' après SCD Type 2 ?**

**2 versions** coexistent dans la table :
- Une ligne **historique fermée** (`is_current = 0`, `date_fin` = date du changement) portant l'ancien PIB (27 000).
- Une ligne **active courante** (`is_current = 1`, `date_fin = '9999-12-31'`) portant le nouveau PIB (28 500).

> **Correctif technique :** le sujet propose `code_insee TEXT PRIMARY KEY` dans le `CREATE TABLE`. Cette contrainte rend le SCD Type 2 impossible : l'insertion d'une 2ᵉ ligne pour la même région déclenche immédiatement une erreur `UNIQUE constraint failed`. La solution est de remplacer la PK par une **clé de substitution auto-incrémentée** (`sk_id`), `code_insee` redevenant un simple attribut non contraint — exactement la piste d'approfondissement suggérée dans le sujet ("colonne sk_key").
>
> **Autre point d'attention :** si l'on enchaîne `scd_type1()` puis `scd_type2()` sur la même base sans réinitialisation, le Type 1 écrase déjà le PIB avant que le Type 2 ne s'exécute. Ce dernier ne détecte alors aucun écart et ne crée aucune version historique. Les trois stratégies SCD sont des **alternatives exclusives** — on en choisit une par dimension dans un entrepôt réel. Dans le script livré, chaque démonstration repart donc d'une sauvegarde de l'état initial (`shutil.copy`) pour rester indépendante et lisible.

**2. Quel type SCD choisir pour corriger une faute de frappe dans un libellé ?**

**SCD Type 1** (écrasement pur). Une faute de frappe est une erreur de saisie, pas un changement métier : il n'y a aucune valeur analytique à conserver l'ancienne orthographe erronée dans l'historique. L'écrasement direct est la stratégie la plus simple et la plus adaptée à une correction de données.

**3. Quel risque pose le SCD Type 2 sur une dimension à fort taux de changement ?**

Chaque modification génère une nouvelle ligne sans jamais supprimer les précédentes. Sur une dimension mise à jour très fréquemment (un indicateur économique quotidien, par exemple), la table grossit indéfiniment, ce qui peut faire exploser l'espace disque et dégrader significativement les performances des jointures et des requêtes d'analyse au fil du temps.

**4. Que se passe-t-il si le PIB change 3 fois de suite avec SCD Type 3 ?**

SCD Type 3 ne retient qu'**une seule valeur précédente** (`prev_pib`). Dès le 2ᵉ changement, la valeur issue du 1ᵉʳ changement est irrémédiablement écrasée dans `prev_pib` par la valeur courante d'avant le 2ᵉ changement. Après 3 modifications successives, seules la valeur actuelle et la valeur immédiatement antérieure subsistent — tout l'historique intermédiaire est définitivement perdu.