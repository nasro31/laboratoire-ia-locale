# Faisabilité d'EMO sur le PC de Nacer — 17/12/2026 (Claude)

> **Note (21/12/2026) :** ce fichier est un journal chronologique. Le verdict ci-dessous date du 17/12, avant les essais ; la suite du fichier et `PISTES_EXPLOREES.md` donnent les résultats.

**Verdict du 17/12 : faisable sur papier, rien n'a encore été téléchargé ni lancé.**

## Machine (mesurée)
- Ryzen 5 5600 (6 cœurs), 31,9 Go de RAM (15,0 libres au moment de la mesure)
- RTX 3060 12 Go (6,8 libres au moment de la mesure)
- Libre : D: 102,7 Go, F: 549,5, H: 168,2. Windows : Python 3.11.9 ; WSL2 Ubuntu : Python 3.12.3

## Modèle (API Hugging Face, fiche, config)
- `allenai/Emo_1b14b_1T` : 54,29 Go en float32, 13,57 milliards de paramètres, licence Apache 2.0
- 128 experts par couche (127 + 1 partagé), 8 actifs par jeton, 16 couches, contexte 4096, données en anglais
- Tous les checkpoints EMO 1b14b vérifiés (1T, 130B, EMO) font la même taille

## Mémoire calculée (poids seuls, hors cache et marge)
| Experts gardés | bf16 | 4 bits (approx.) |
|---|---|---|
| 8 | 3,0 Go | 0,8 |
| 16 | 4,6 Go | 1,3 |
| 32 | 7,8 Go | 2,2 |
| 64 | 14,3 Go | 4,0 |
| 128 (tous) | 27,1 Go | 7,6 |

## Code
- `modeling_emo.py` (HF) : recherche de motifs seulement (réseau, sous-processus, eval/exec, ouverture de fichiers) : aucun trouvé. Pas une lecture complète. `configuration_emo.py` pas encore examiné.
- Sélection : `src/hf_training/greedy_prune_layerwise.py`, bf16, `device_map="auto"`, option `--device`. Pas de dépendance cluster repérée dans les lignes examinées ; `data_utils` non vérifié.
- Les scripts `scripts/selective_hf/*` enchaînent sélection + fine-tuning + évaluation : ne pas les lancer tels quels.

## Risques
- Modèle complet bf16 = carte + RAM presque pleines : fermer les applications, lenteur probable.
- Un sous-ensemble choisi avec le modèle 4 bits peut différer de celui en bf16 : garder la même précision entre comparaisons.
- Changer d'experts en masquant le routeur du modèle complet teste la qualité, pas l'économie de mémoire ni le coût de chargement.

## Approche hybride GPU + RAM + SSD (ajout du 17/12/2026, proposition ChatGPT collée par Nacer, vérifiée par Claude)
Nacer accepte une génération lente. Critère : temps d'attente acceptable, pas « tout tient dans le GPU ».

**Vérifié**
- D: est un SSD NVMe (Samsung MZVLB256, 102,7 Go libres) ; C: aussi (TEAM 512 Go). F: et H: sont en USB : à éviter pour charger des experts.
- `modeling_emo.py` : `_no_split_modules = ["EmoDecoderLayer"]`, donc la répartition automatique (`device_map="auto"`) garde chaque couche entière. CORRIGE le 17/12 : Accelerate sait aussi décharger expert par expert (`disk_offload`, vérifié en miniature ci-dessous).
- La boucle du bloc MoE appelle les 128 experts à chaque passage, même ceux sans aucun jeton. Un chargement expert par expert sans modification chargerait donc tout.

**Calculé (pas mesuré)**
- Un expert d'une couche = 12,6 Mo en bf16. Un jeton utilise 8 experts x 16 couches = 1,6 Go, génération jeton par jeton, sans cache, poids des experts seuls. Pendant la lecture du prompt, compter l'union des experts de tous les jetons : bien plus.

**Deux expériences**
- A. Référence : modèle complet réparti GPU + RAM par Accelerate (SSD si besoin), sélection d'experts inchangée.
- B. Experts à la demande : sauter les experts sans jeton, garder les plus utilisés sur GPU/RAM, lire les autres sur D:. A développer. D'abord vérifier que B donne les mêmes sorties que A, puis seulement tester le changement de sélection.
- Mesurer : secondes par jeton, Go lus par jeton, taux d'experts déjà en mémoire, VRAM et RAM maximales.

## Test du saut des experts inutilisés (17/12/2026, sans téléchargement)
Script : `tests/test_saut_experts.py`. Vrai code du bloc MoE (révision 007852b1), poids aléatoires, taille réduite, CPU.
- Correction : `if top_x.numel() == 0: continue`, placée avant l'appel de l'expert.
- Sorties identiques au bit près avec l'original : 300 essais (float32 et bfloat16 ; 1, 8 et 64 jetons).
- Experts appelés par couche pour 1 jeton : 128 -> 8. Avec `disk_offload` d'Accelerate : 128 -> 8 chargés.
- Pour 8 et 64 jetons : 47 et 124 sur 128. Routage aléatoire : ne prédit pas le comportement d'EMO, entraîné à regrouper ses experts.
- Non prouvé : modèle complet, vitesse, qualité, cache RAM/VRAM.

## Budget disque sur D: (102,7 Go libres)
- Checkpoint 54,3 Go + copie bf16 pour le déchargement 27,1 Go = 81,4 Go ; reste environ 21 Go.
- Copie de déchargement en float32 : 108,6 Go, ne tient pas. Convertir en bf16 d'abord.

## Validation prévue sur le vrai modèle
Mêmes experts sélectionnés, logits identiques (même appareil et même précision) ou sous une tolérance fixée avant l'essai (appareils différents), puis mêmes jetons sans échantillonnage.

## Protocole de mesure (17/12/2026, relecture ChatGPT, validée par Claude)
Décision : garder la correction ; téléchargement toujours en pause.

Mesurer séparément, pour la lecture du prompt puis pour la génération :
1. appels et chargements d'experts ;
2. octets réellement lus sur le SSD (Windows garde des fichiers en RAM : un chargement n'est pas toujours une lecture physique) ;
3. pics de RAM et de VRAM ;
4. temps de lecture du prompt, puis temps par jeton généré.

Avant de télécharger : 81,4 Go est un scénario, pas un pic garanti. Vérifier les fichiers temporaires et caches du téléchargement, convertir en bf16 fichier par fichier, et s'arrêter si D: passe sous 15 Go libres (seuil proposé, ajustable).

Deux objectifs à ne pas mélanger :
- Chargement à la demande : même résultat, moins de ressources.
- Changement de sélection d'experts : chercher un gain de qualité. Le premier ne prouve rien sur le second.

## Contrôle avant téléchargement (reprise du projet, en Gio)
- D: 102,67 libres. Modèle 50,56 (24 fichiers, le plus gros 4,65). Copie bf16 25,27. Environnement Python : 5 environ (estimation).
- Reste prévu au pire : environ 21,8, au-dessus du seuil de 15. L'original est compté comme conservé.
- C: 179,06 libres. HF_HOME non défini : utiliser `--local-dir` sur D:, sinon le cache va sur C:.
- Révision à figer : 007852b1e3d22222f8ee03c6a53fa30e47898dcb.
- BLOQUANT : torch 2.12.0+cpu, CUDA indisponible. Il faut une version CUDA (roue torch 2.16.0+cu135 pour Python 3.11 : 571 Mo à télécharger ; le pilote 621.40 annonce CUDA 13.5).
- BLOQUANT : transformers 5.12.0 n'a plus `transformers.utils.generic.OutputRecorder`, importé par `modeling_emo.py`. Le modèle a été enregistré avec 4.57.1 : utiliser cette version.
- Solution : environnement isolé `D:\Projet_EMO\.venv`, sans toucher au Python du système.
- RAM libre 15,4, VRAM libre 6,6 : trop peu pour le modèle complet bf16 (25,27) ; fermer des applications avant l'essai.

## Environnement installé et vérifié
- `D:\Projet_EMO\.venv` (3,8 Go) : Python 3.11.9, torch 2.16.0+cu135, transformers 4.57.1, accelerate 1.14.0. Python du système inchangé. Les deux blocages ci-dessus sont levés.
- Code d'EMO relu (révision 007852b1), `modeling_emo.py` et `configuration_emo.py` : calcul seulement, aucun accès réseau, fichier ou commande vu. Copies non modifiées dans `tests/emo_src/`.
- `tests/test_saut_experts.py` : réussi sur processeur et sur RTX 3060.
- `tests/test_mini_emo_complet.py` (4 couches, poids aléatoires, logits + routage + génération de 20 jetons) : sorties identiques au bit près, appels d'experts 32256 -> environ 2486, sur processeur et sur carte, en float32 et bfloat16.
- PIEGE : appliquer `saut_experts.appliquer()` AVANT de créer le modèle. Après un premier passage, transformers fige l'ancien forward sur chaque bloc et la correction est ignorée sans erreur. Toujours compter les appels.
- D: 98,94 Gio libres. Après modèle (50,56) et copie bf16 (25,27) : environ 23,1.
- Reste non testé : vrais poids, vitesse, mémoire, qualité.

## Vrais poids (19/12/2026)

- Téléchargement : 24/24 fichiers conformes (taille et empreinte) ; code identique à celui relu.
- Copie bf16 : 6259 tenseurs relus et conformes, 25,27 Gio, écart relatif maximal par tenseur 0,21 %.
- Non testé : qualité, longues invites.

## Premier essai réel (19/12/2026)

Invite de 5 jetons, génération gloutonne, 3 couches sur la carte, 13 sur le SSD, mêmes places pour les deux versions.

| | Origine (4 jetons) | Corrigée (8 jetons) |
|---|---|---|
| Invite | 27,9 s | 5,8 s |
| Par jeton ensuite (médiane) | 34,2 s | 1,9 s |
| Appels d'experts par jeton | 2048 | 128 |
| Lu physiquement sur le SSD par jeton | 20,4 Gio | 0,01 à 0,6 Gio |
| Pic sur la carte | 5,4 Gio | 5,4 Gio |

- Logits identiques au bit près (4 étapes à places égales ; 8 étapes contre un autre placement).
- Limites : une seule invite, très courte ; le cache de fichiers de Windows garde en RAM les experts déjà lus ; qualité non évaluée.
- Un essai avec 5,7 Gio de budget processeur a été coupé par la sécurité (mémoire réservable tombée à 0,1 Gio).

## Six textes variés (19/12/2026)

- Corrigé, 7 à 267 jetons lus, jusqu'à 20 générés : 1,82 à 1,92 s par jeton (médianes) ; lecture de l'invite 7,3 à 12,0 s ; SSD ≤ 0,10 Gio par jeton (cache de fichiers de Windows).
- Origine sur deux textes (2 étapes) : 33 à 35 s par étape ; logits identiques au bit près.
- 258 à 533 experts différents utilisés par texte en génération, sur 2048.
- Chargement des 312 tenseurs d'un jeton : 0,65 s en rouvrant le fichier à chaque fois, 0,13 s fichiers gardés ouverts, 0,12 s depuis la RAM. Le SSD n'est donc pas le frein actuel ; le reste des 1,8 s n'est pas encore attribué précisément.
- Cache LRU simulé à partir des experts relevés : 77 % trouvés avec 2 Gio, 89 % avec 4, 93 % avec 6 (simulation, pas un gain de vitesse mesuré).
- Qualité : lecture à l'œil seulement, aucune mesure.

## Chargeur d'experts avec cache (19/12/2026)

Mêmes six textes, un passage par taille, dans cet ordre (le cache de fichiers de Windows était plus chaud pour les derniers).

| Cache sur la carte | Médiane par jeton | Moyenne | Lecture de l'invite | Pic carte |
|---|---|---|---|---|
| Accelerate + saut (avant) | 1,82 à 1,92 s | - | 7,3 à 12,0 s | 5,5 Gio |
| 1 Gio | 0,267 s | 0,304 s | 3,0 à 8,2 s | 2,4 Gio |
| 4 Gio | 0,126 s | 0,143 s | 2,5 à 5,0 s | 5,4 Gio |
| 6 Gio | 0,110 s | 0,122 s | 1,7 à 3,1 s | 7,4 Gio |

- Logits et jetons identiques au bit près à la version corrigée sur les six textes et les trois tailles.
- Deux causes traitées : fichier rouvert à chaque tenseur ; une interrogation de la carte par expert, même inutile.
- Limites : réponses de 20 jetons au plus ; démarrage à froid (PC juste allumé) et qualité non mesurés.

## 20 cas, référence avec tous les experts disponibles (19/12/2026)

Quatre exemples dans l'invite, réponse gloutonne, score strict ; détail dans `resultats/eval20_reference.json`.

| Famille | Justes | Log-probabilité moyenne de la bonne réponse |
|---|---|---|
| Faits | 4/4 | -0,08 |
| Calcul | 4/4 | -0,06 |
| Code | 2/4 | -0,66 |
| Logique | 2/4 | -1,16 |
| Mixte (deux étapes) | 0/4 | -1,88 |
| Total | 12/20 | -0,767 |

- 20 cas, c'est trop peu pour conclure sur de petits écarts : regarder aussi la log-probabilité, puis passer à 100 cas ou plus.
- EMO choisit déjà librement ses 8 experts à chaque jeton. La référence est donc un routage libre ; limiter le groupe d'experts peut surtout économiser, un gain de qualité reste à démontrer.
- EMO est un modèle de base (préentraîné), pas un assistant entraîné au dialogue.

## Groupes d'experts limités, 20 cas (20/12/2026)

Script `evaluation/comparer.py K [stratégies]` : masque (-inf avant le softmax) sur les experts routés hors du groupe, l'expert partagé reste toujours. Contrôle : K=127 redonne exactement la référence (12/20, -0,767). Détail : `resultats/eval20_groupes_K32.json`, `..._K16.json`, journal `resultats/comparer_K32_K16.log`.

| Groupe par couche (sur 127) | Choix | Justes | Log-prob. moyenne |
|---|---|---|---|
| tous | routeur libre | 12/20 | -0,767 |
| 32 | d'après la question | 11/20 | -0,987 |
| 32 | hasard | 6/20 | -1,938 |
| 32 | évolutif | 11/20 | -0,987 |
| 16 | d'après la question | 12/20 | -0,988 |
| 16 | hasard | 2/20 | -3,011 |
| 16 | évolutif | 13/20 | -0,988 |

- Groupe choisi d'après la question : le score reste à 11-12/20, la log-probabilité baisse un peu (-0,77 → -0,99). Au hasard : effondrement (6/20 puis 2/20). Le choix compte, pas seulement la taille.
- Évolutif = groupe recalculé après chaque jeton, sans retour arrière. La log-probabilité est mesurée avec le groupe de départ, donc identique à « question ». Seul écart : 1 cas de logique de plus à K=16, dans le bruit. Les réponses font 1 à 3 jetons : ces cas ne peuvent presque pas montrer l'effet d'un changement en cours de réponse.
- Mémoire nécessaire en théorie (experts ~11,7 Mio, 16 couches) : ~3,2 Gio pour K=16, ~6,2 Gio pour K=32, contre ~24 Gio pour tous. Non mesurée ici : le cache restait fixé à 4 Gio (pic carte 5,3 Gio dans tous les cas).
- Limite : le choix « question » demande un passage complet de la question avec tous les experts.
- 20 cas : trop peu pour départager 16/32/évolutif. Il faut 100 cas, dont des réponses longues pour l'évolutif.

## Jeu fixe de 100 cas et référence tous experts (20/12/2026)

- `evaluation/cas_100.jsonl` (généré par `evaluation/creer_cas100.py`), **figé** : SHA-256 `a928cb379ff8aa21723cb85f8bdd57a0feb4281dd240497da3699cf116b75ade`. 80 courts (faits, calcul, code, logique, mixte : 16 chacun) + 10 `long_calcul` + 10 `long_combine` (faits + calcul + code). Aucune question commune avec `cas_20`.
- Longs : deux exemples rédigés dans l'invite ; critères vérifiables = réponse finale + étapes (nombres après « = » dans le corrigé, retrouvés dans la réponse).
- Règle de score des longs corrigée avant toute comparaison : dernier nombre après le dernier « answer is », sinon dernier nombre de la réponse. L'ancienne règle stricte comptait faux 6 réponses justes, par exemple « 60 - 17 = 43 pencils left » (ancien score conservé dans `juste_strict`).
- Référence (`python evaluation/comparer.py 127 tous --cas cas_100.jsonl`, résultat `resultats/eval100_groupes_K127_tous.json`) :

| Famille | Justes | Log-prob. moyenne |
|---|---|---|
| Faits | 16/16 | -0,16 |
| Calcul | 15/16 | -0,13 |
| Code | 11/16 | -0,53 |
| Logique | 14/16 | -0,72 |
| Mixte | 6/16 | -0,89 |
| Long calcul | 5/10 (étapes 15/21) | -0,50 |
| Long combiné | 5/10 (étapes 8/14) | -0,58 |
| **Total** | **72/100** | -0,498 |

- Longs : 12 à 52 jetons générés (médiane 33), ~8,6 s par cas ; courts ~4,4 s. Total 539 s, pic carte 5,4 Gio.
- Erreurs typiques des longs : une étape oubliée (« 150 pages lues » au lieu des 90 restantes), une donnée oubliée (le stylo à 2 dollars). Le routage évolutif a donc des réponses de 30 jetons environ pour agir.

## Groupes de 16 experts sur le jeu fixe de 100 cas (20/12/2026)

`python evaluation/comparer.py 16 question hasard evolutif --cas cas_100.jsonl` (empreinte du jeu vérifiée avant) ; résultat `resultats/eval100_groupes_K16_question_hasard_evolutif.json`, journal `resultats/eval100_K16.log`.

| Stratégie | Justes | Courts (80) | Longs (20) | Étapes des longs | Log-prob. | Experts du groupe par cas |
|---|---|---|---|---|---|---|
| Tous (référence) | 72 | 62 | 10 | 23/35 | -0,498 | tous (2032) |
| Question, K=16 | 67 | 60 | 7 | 16/35 | -0,583 | 256 |
| Hasard, K=16 | 12 | 12 | 0 | 1/35 | -2,531 | 256 |
| Évolutif, K=16 | 69 | 61 | 8 | 20/35 | -0,583 | 280 en moyenne |

- Question contre référence : 5 cas gagnés, 10 perdus (surtout logique et longs). La perte est réelle mais modérée pour 8 fois moins d'experts.
- Évolutif contre question : quasi identique sur les courts (1 à 3 jetons) ; sur les longs, 8 contre 7 justes et 20 contre 16 étapes. Il récupère environ la moitié de l'écart d'étapes avec la référence (16 → 20 sur 23), pour ~10 % d'experts en plus (~134 entrées de groupe par cas long, ~8 par couche).
- Prudence : 20 cas longs, l'écart de justes (1 cas) est dans le bruit ; les étapes donnent un signal un peu plus fin, mais encore faible.
- Mémoire de la carte non mesurée par stratégie : cache fixé à 4 Gio (pic 5,4 Gio partout).

## Oracle à 16 experts sur le jeu fixe de 100 cas (20/12/2026)

`python evaluation/comparer.py 16 oracle_ref oracle_corrige --cas cas_100.jsonl` (empreinte du jeu vérifiée avant ; copie du script avant modification : `evaluation/comparer.py.avant_oracle`). Résultat `resultats/eval100_groupes_K16_oracle_ref_oracle_corrige.json`, journal `resultats/eval100_K16_oracle.log`. 389 s + 364 s, pic carte 5,4 Gio (cache toujours fixé à 4 Gio).

Oracle = groupe choisi **après coup** : les 16 experts par couche les plus choisis par le routeur libre sur la question **plus** une réponse connue d'avance.
- `oracle_ref` : plus la réponse produite par la référence tous experts.
- `oracle_corrige` : plus le corrigé (borne optimiste : le groupe a « vu » la bonne réponse).

| Stratégie (K=16 sauf référence) | Justes | Courts (80) | Longs (20) | Étapes des longs | Log-prob. |
|---|---|---|---|---|---|
| Tous (référence) | 72 | 62 | 10 | 23/35 | -0,498 |
| Question | 67 | 60 | 7 | 16/35 | -0,583 |
| Évolutif | 69 | 61 | 8 | 20/35 | -0,583 |
| Oracle réf. | 64 | 57 | 7 | 15/35 | -0,562 |
| Oracle corrigé | 66 | 56 | 10 | 21/35 | -0,550 |

- Courts : l'oracle ne fait **pas mieux** que « question » (56-57 contre 60). La réponse ne fait que 1 à 3 jetons : le groupe reste dicté par la question, et les écarts (code, logique) sont du bruit de choix. Avec ce choix à la fréquence, savoir la réponse n'aide pas : la perte des courts ne vient pas d'un « mauvais sous-ensemble » repérable par fréquence.
- Longs : l'oracle corrigé rejoint la référence en justes (10/20) et presque en étapes (21 contre 23). L'évolutif, sans rien savoir d'avance, arrive à 8/20 et 20 étapes : il récupère l'essentiel de ce que l'oracle récupère.
- Log-probabilité : l'oracle gagne un peu (-0,58 → -0,55) ; il reste loin de la référence (-0,50).
- Meilleur des trois groupes au cas par cas (question, oracle réf., oracle corrigé) : 72/100. Mais ce choix au cas par cas profite du hasard des petits écarts : ce n'est pas une stratégie réalisable.
- Conclusion provisoire : à K=16, l'écart restant tient surtout à la taille du groupe, pas à son choix. Seules les réponses longues montrent un gain récupérable, que l'évolutif capte déjà en grande partie. Ce signal est encore faible (20 cas longs).

## Mémoire réelle de la carte à 16 experts (20/12/2026)

Option `--cache G` ajoutée à `evaluation/comparer.py` (copie avant : `comparer.py.avant_cache`), plus le temps et les chargements pendant la génération. Journal `resultats/eval100_memoire.log`, résultats `resultats/eval100_groupes_K16_question_evolutif_cache3.2.json`, `..._K16_question_cache2.json`, `..._K16_question_cache1.json`, `..._K127_tous_cache3.2.json`.

Un expert = 12 Mio. Groupe K=16 = 16 couches × (16 routés + 1 partagé) = 272 experts = 3,19 Gio → cache de 3,2 Gio (273 places).

| Stratégie | Cache | Pic carte (alloué / réservé) | Justes | Génération* | Chargements SSD par jeton* | Total 100 cas |
|---|---|---|---|---|---|---|
| Tous | 4 Gio (avant) | 5,38 Gio | 72 | - | - | 539 s |
| **Tous** | **3,2 Gio** | 4,58 / 4,80 Gio | 72 | **0,363 s/jeton** | 161 | 573 s |
| **Question K=16** | **3,2 Gio** | 4,59 / 4,83 Gio | 67 | **0,103 s/jeton** | **0** | 383 s |
| Évolutif K=16 | 3,2 Gio | 4,59 / 4,83 Gio | 69 | 0,110 s/jeton | 2,1 | 382 s |
| Question K=16 | 2 Gio | 3,38 / 3,62 Gio | 67 | 0,179 s/jeton | 51 | 471 s |
| Question K=16 | 1 Gio | 2,38 / 2,63 Gio | 67 | 0,312 s/jeton | 143 | 595 s |

\* Génération = boucle de réponse, **lecture de l'invite comprise** (premier passage). Les courts (1 à 3 jetons) sont donc dominés par l'invite ; longs seuls : tous 0,192 s/jeton (62 chargements/jeton), question 0,099 (0), évolutif 0,106 (2,0).

- Réponses et log-probabilités identiques au bit près entre 4 / 3,2 / 2 / 1 Gio (100/100 pour chaque stratégie) : la taille du cache ne change que la vitesse.
- À mémoire égale (3,2 Gio de cache, ~4,6 Gio de pic carte), le groupe de 16 génère **3,5 fois plus vite** que tous les experts : 0 rechargement contre 161 par jeton. En échange, il fait 67 au lieu de 72 (69 pour l'évolutif).
- Le reste de la carte (attention, routeurs, vocabulaire, activations) pèse ~1,4 Gio. Avec K=16, le minimum utile est donc ~4,6 Gio de carte. En dessous, ça marche encore mais ça ralentit : 0,18 s/jeton à 2 Gio, 0,31 s à 1 Gio.
- Pour atteindre ~0,11 s/jeton, tous les experts demandaient ~6 Gio de cache (mesure du 19/12 sur 6 autres textes, ~7,4 Gio de pic). L'économie à vitesse égale est donc de l'ordre de **3 Gio de carte**. C'est à confirmer avec une mesure « tous à 6 Gio » sur ce jeu.
- Limite : « question » fait d'abord un passage de l'invite avec tous les experts pour choisir le groupe ; ce passage remplit le cache d'experts hors groupe. Il est compris dans le total (383 s), pas dans la génération.

## Évolutif avec retour au cache KV — réglages fixés avant l'essai (20/12/2026)

- Stratégies `evolutif_kv4`, `evolutif_kv16`, `evolutif_kvtout` dans `evaluation/comparer.py` (copie avant : `comparer.py.avant_kv`). K=16, cache 3,2 Gio, jeu `cas_100.jsonl` inchangé.
- Le groupe évolue comme dans « évolutif ». **Seuil fixé avant l'essai : 16 experts entrés dans le groupe (total des 16 couches) depuis le dernier retour.** À ce seuil, les N derniers jetons générés (N = 4, 16 ou toute la réponse) sont retirés du cache KV, puis recalculés avec le nouveau groupe. Les jetons restent les mêmes ; seuls les suivants peuvent changer.
- On relève : justes, étapes des longs, temps de génération, jetons recalculés, nombre de retours.
- Contrôle sur 3 cas longs : l'évolutif simple redonne exactement ses réponses du jeu de 100 ; 5 à 7 retours par cas.
- Lecture prévue : **exploratoire**. Seuls les 20 cas longs peuvent montrer un effet ; 1 ou 2 cas d'écart sont dans le bruit.

### Résultats (20/12/2026, exploratoires)

`python evaluation/comparer.py 16 evolutif_kv4 evolutif_kv16 evolutif_kvtout --cache 3.2 --cas cas_100.jsonl`. Résultat : `resultats/eval100_groupes_K16_evolutif_kv4_evolutif_kv16_evolutif_kvtout_cache3.2.json`. Journal : `resultats/eval100_K16_evolutif_kv.log`. Pic carte 4,59 Gio partout.

| Stratégie (K=16 sauf tous) | Justes | Courts (80) | Longs (20) | Étapes | Génération des longs | Jetons recalculés (longs) | Retours |
|---|---|---|---|---|---|---|---|
| Tous (cache 3,2 Gio) | 72 | 62 | 10 | 23/35 | 0,192 s/jeton | - | - |
| Question | 67 | 60 | 7 | 16/35 | 0,099 s/jeton | - | - |
| Évolutif sans retour | 69 | 61 | 8 | 20/35 | 0,106 s/jeton | 0 | 0 |
| Évolutif + KV, N=4 | **71** | 61 | **10** | **22/35** | 0,110 s/jeton | 550 (0,75/jeton) | 146 |
| Évolutif + KV, N=16 | 70 | 61 | 9 | 21/35 | 0,110 s/jeton | 1655 (2,25/jeton) | 141 |
| Évolutif + KV, tout | 69 | 61 | 8 | 20/35 | 0,111 s/jeton | 2457 (3,40/jeton) | 138 |

- Courts : rien ne change (1 à 3 jetons, le seuil n'est jamais atteint).
- Longs : N=4 rejoint la référence en justes (10/20) et presque en étapes (22 contre 23). Gagnés par rapport à l'évolutif simple : `long_calcul_4` et `long_calcul_6` ; aucun perdu. N=16 : +1 (`long_calcul_6`). N=tout : aucun changement.
- Coût : faible. Les jetons recalculés passent dans le même passage que le jeton suivant : la génération passe de 0,106 à 0,110 s/jeton, et la mémoire ne bouge pas.
- Prudence : l'écart tient à 2 cas sur 20 et ne croît pas avec N (« tout » ne fait pas mieux). C'est compatible avec du bruit. À confirmer sur plus de cas longs (au moins 50) avant de construire une porte dynamique (étape 6).

## Jeu de 60 cas longs pour confirmer N=4 — fixé avant l'essai (20/12/2026)

- `evaluation/cas_longs60.jsonl` (généré par `evaluation/creer_cas_longs.py`), **figé** : SHA-256 `2ba3cd34508e7befdc5e095c599d468974d7b563e797dd02afc7d6c701290c18`. 40 `long_calcul` + 20 `long_combine`, même format et mêmes exemples d'invite que les longs de `cas_100`. Aucune question commune avec `cas_20` ni `cas_100`. Réponses vérifiées par le calcul dans le script.
- Essai prévu, mêmes réglages qu'avant (K=16, seuil 16, cache 3,2 Gio) : `tous`, `question`, `evolutif`, `evolutif_kv4`.
- Critère fixé avant l'essai : N=4 est confirmé s'il bat l'évolutif simple d'au moins 3 cas sur 60, sans perdre d'étapes. Sinon, l'écart vu sur `cas_100` est considéré comme du bruit.

### Résultats sur les 60 cas longs (20/12/2026)

Résultats : `resultats/evallongs60_groupes_K16_question_evolutif_evolutif_kv4_cache3.2.json` et `resultats/evallongs60_groupes_K127_tous_cache3.2.json`. Journal : `resultats/evallongs60.log` (21:45 → 22:21). Pic carte 4,6 Gio partout.

| Stratégie (cache 3,2 Gio) | Justes /60 | Long calcul /40 | Long combiné /20 | Étapes | Jetons recalculés |
|---|---|---|---|---|---|
| Tous | 26 | 17 | 9 | 58/118 | - |
| Question K=16 | 22 | 16 | 6 | 54/118 | - |
| Évolutif K=16 | 21 | 14 | 7 | 54/118 | 0 |
| Évolutif + KV N=4 | 19 | 13 | 6 | 49/118 | 1397 (374 retours) |

- **Critère non atteint** : N=4 fait 2 cas de moins que l'évolutif simple (1 gagné, 3 perdus) et 5 étapes de moins. Le gain vu sur `cas_100` (71 contre 69) était donc du bruit.
- L'évolutif simple ne bat pas non plus « question » ici (21 contre 22, mêmes étapes). Sur 80 cas longs au total (20 + 60), les trois stratégies K=16 sont à égalité aux erreurs près.
- L'écart avec tous les experts reste net : 26 contre 19 à 22. Il ne se rattrape ni en changeant le choix du groupe (oracle), ni en le faisant évoluer, ni en recalculant le cache KV.
- Vitesse de ce passage non comparable : 0,14 à 0,18 s/jeton pour « question » et N=4, contre 0,10 à 0,11 lors des essais précédents. Les réponses ne dépendent pas du temps ; un autre programme utilisait probablement la machine.
- Conclusion : à K=16, c'est la **taille** du groupe qui coûte des points, pas son choix ni son moment. Le routage dynamique (étapes 4 à 6) n'apporte pas de gain mesurable. Prochaine piste utile : la courbe qualité / mémoire en fonction de K (par exemple K=24 et 32, avec cache 4,8 et 6,2 Gio), pour choisir le meilleur compromis pour une carte donnée.

## Courbe qualité / mémoire selon K — lancée le 20/12/2026 à 22:3x

- Stratégie « question » à K=24 (groupe 16 × 25 = 400 experts = 4,69 Gio, cache 4,8 Gio) et K=32 (528 experts = 6,19 Gio ; cache limité à 5,6 Gio car ~5,2 Gio de la carte sont pris par d'autres programmes → quelques rechargements attendus). Jeux `cas_100` et `cas_longs60`, empreintes vérifiées avant.

### Résultats (20/12/2026, 22:29 → 23:01)

Journal `resultats/courbe_K.log` ; résultats `resultats/eval100_groupes_K24_question_cache4.8.json`, `..._K32_question_cache5.6.json`, `resultats/evallongs60_groupes_K24_question_cache4.8.json`, `..._K32_question_cache5.6.json`.

| Groupe par couche | Cache | Pic carte | cas_100 | cas_longs60 | Total /160 | Étapes longs /153 | Log-prob. cas_100 | Génération des longs |
|---|---|---|---|---|---|---|---|---|
| 16 (question) | 3,2 Gio | 4,6 Gio | 67 | 22 | 89 | 70 | -0,583 | 0,10 s/jeton, 0 rechargement |
| 24 (question) | 4,8 Gio | 6,2 Gio | 65 | 24 | 89 | 69 | -0,594 | 0,09 s/jeton, 0 rechargement |
| 32 (question) | 5,6 Gio | 7,0 Gio | 64 | 21 | 85 | 63 | -0,610 | 0,14 s/jeton, 17 rechargements/jeton |
| tous (127) | 3,2 Gio | 4,6 Gio | 72 | 26 | 98 | 81 | -0,498 | 0,19 s/jeton, 63 rechargements/jeton |

- **Aucun gain de 16 à 32** : 89, 89 puis 85 sur 160, et la log-probabilité **baisse** légèrement quand K monte (-0,583 → -0,594 → -0,610). Pourtant, K=127 redonne exactement « tous » (-0,498 ; contrôle du 20/12 sur 20 cas). La courbe n'est donc pas monotone : c'est une **anomalie à expliquer** avant toute conclusion sur le choix de K.
- Hypothèse à vérifier : avec une question de 10 à 20 jetons, le routeur ne choisit qu'une partie des 127 experts. Au-delà des ~16 premiers, le classement « question » départage peut-être des experts jamais choisis (égalité à 0, donc choix arbitraire). Seconde piste : l'effet du masque sur la normalisation des poids du routeur.
- Mémoire : K=24 tient sans rechargement avec 4,8 Gio de cache (pic 6,2 Gio). K=32 ne tient pas sur cette carte tant que ~5,2 Gio sont pris par d'autres programmes : à 5,6 Gio de cache, il recharge 17 experts par jeton. Les réponses n'en dépendent pas.
- Conclusion provisoire : pour cette carte, **K=16 reste le meilleur compromis** (même qualité que K=24, 1,6 Gio de moins). L'écart avec tous les experts (89 contre 98 sur 160) ne se comble pas en passant à 24 ou 32 experts.

### Cause de l'anomalie (20/12/2026, 23:1x → 23:35)

Script `evaluation/diagnostic_K.py` (log-probabilité du corrigé seule, mêmes invites, `cas_100`), résultat `resultats/diagnostic_K_cas_100.json`, journal `resultats/diagnostic_K.log` (1288 s).

| Log-probabilité moyenne | K=16 | K=32 | K=64 |
|---|---|---|---|
| compte (classement actuel, masque -inf) | -0,573 | -0,614 | -0,644 |
| proba (classement par probabilité cumulée) | -0,548 | -0,561 | -0,600 |
| **compte + poids d'origine** | **-0,545** | **-0,518** | **-0,514** |
| tous (référence) | -0,498 | | |

- **Cause principale : le calcul des poids sous masque.** EMO (`norm_topk_prob: false`) donne à chaque expert routé sa probabilité softmax. Avec le masque -inf, ce softmax ne porte que sur les experts du groupe, ce qui change les poids. Avec les poids d'origine (softmax sur les 127, mêmes experts choisis), la courbe redevient normale : elle monte avec K et rejoint presque la référence à K=32-64. Les poids d'origine sont meilleurs dans 58 cas sur 100 à K=16, 81 à K=32 et 79 à K=64.
- **Cause secondaire : le classement au compte.** Une question de ~18 jetons n'utilise que ~31 experts par couche. Le groupe « compte » contient donc 4 experts jamais choisis à K=32 et 34 à K=64, départagés arbitrairement. Le classement est aussi fragile : de petits écarts numériques entre deux passages changent le groupe (jusqu'à 0,9 d'écart de log-probabilité sur un cas, même si la moyenne bouge peu : -0,573 ici contre -0,583 dans `comparer.py`). Le classement par probabilité fait mieux à K égal.
- Conséquence : les comparaisons K=16 / 24 / 32 et toutes les stratégies masquées (question, évolutif, oracle, KV) ont été faites avec des poids déformés. Les scores mesurés restent valables pour ce réglage, mais ils sous-estiment probablement ce que donne un groupe d'experts limité.
- Prochaine étape : refaire la génération (scores justes) avec les poids d'origine, et le classement par probabilité, à K=16 et 32 sur `cas_100` + `cas_longs60`.

## Scores avec les poids d'origine — lancé le 20/12/2026

- `comparer.py` : option `--poids-origine` et stratégie `proba` ajoutées (copie avant : `comparer.py.avant_poids`). Contrôles sur 3 cas longs : sans l'option, réponses identiques à avant ; `tous` avec l'option, identique à la référence ; avec l'option, log-probabilité meilleure sur les 3 cas.
- Essai : K=16 `question` + `proba` (cache 3,2 Gio) et K=32 `proba` (cache 5,6 Gio), avec `--poids-origine`, sur `cas_100` et `cas_longs60`. Comparaison avec les mêmes stratégies sans l'option, et avec `tous`.

### Résultats (20/12 23:44 → 21/12 00:26)

Journal `resultats/poids_origine.log` ; résultats `resultats/eval100_groupes_K16_question_proba_cache3.2_poidsorig.json`, `resultats/evallongs60_groupes_K16_question_proba_cache3.2_poidsorig.json`, `..._K32_proba_cache5.6_poidsorig.json` (les deux jeux).

| Stratégie | cas_100 | cas_longs60 | Total /160 | Étapes /153 | Log-prob. cas_100 | Log-prob. longs60 | Pic carte |
|---|---|---|---|---|---|---|---|
| Tous (référence) | 72 | 26 | 98 | 81 | -0,498 | -0,610 | 4,6 Gio (cache 3,2) |
| K=16 question, poids masqués (avant) | 67 | 22 | 89 | 70 | -0,583 | -0,744 | 4,6 Gio |
| K=16 question, poids d'origine | 74 | 17 | 91 | 74 | -0,548 | -0,682 | 4,6 Gio |
| K=16 proba, poids d'origine | 72 | 17 | 89 | 73 | -0,533 | -0,678 | 4,6 Gio |
| K=32 question, poids masqués (avant) | 64 | 21 | 85 | 63 | -0,610 | -0,765 | 7,0 Gio |
| **K=32 proba, poids d'origine** | **75** | **25** | **100** | 77 | **-0,498** | -0,672 | 7,0 Gio (cache 5,6) |

- **K=32 + poids d'origine + classement par probabilité égale tous les experts** : 100 contre 98 sur 160, même log-probabilité sur `cas_100` (-0,498), avec un quart des experts par couche. Il en coûte un peu sur les longs (25 contre 26, 77 étapes contre 81, log-prob. -0,672 contre -0,610).
- K=16 + poids d'origine : log-probabilité nettement meilleure qu'avant, mais scores partagés (74 sur `cas_100`, mais seulement 17 sur les longs). Il reste sous la référence (89-91 contre 98).
- La correction des poids est donc le vrai levier : c'est elle qui rend utiles les groupes plus grands. Les stratégies dynamiques (évolutif, KV) restent à refaire avec les poids d'origine avant de conclure sur elles.
- Mémoire : K=32 entier demande 6,2 Gio de cache (pic ~7,6 Gio) ; à 5,6 Gio il tourne avec quelques rechargements, car la dictée Whisper occupe 3,9 Gio de la carte.

## Reprise du 21/12/2026 — dynamique et taille de groupe avec les poids d'origine

Lancé depuis une autre session (téléphone). Dictée Whisper arrêtée vers 09:15 à la demande de Nacer (carte libérée pour K=32 entier). Journal `resultats/reprise_2026-12-21.log` (09:07 → 10:17). Toutes les stratégies masquées avec `--poids-origine`. Jeux `cas_100` et `cas_longs60` inchangés.
Résultats : `resultats/eval100_|evallongs60_groupes_K16_evolutif_evolutif_kv4_cache3.2_poidsorig.json`, `..._K24_proba_cache4.8_poidsorig.json`, `..._K32_proba_cache6.2_poidsorig.json`, `..._K127_tous_cache6.json`.

| Stratégie | cas_100 | cas_longs60 | Total /160 | Log-prob. cas_100 | Log-prob. longs60 | Cache | Pic carte | Génération longs | Chargements pendant la génération (longs) |
|---|---|---|---|---|---|---|---|---|---|
| Tous (référence) | 72 | 26 | 98 | -0,498 | -0,610 | 3,2 Gio | 4,6 Gio | 0,192 s/jeton | 126 895 |
| Tous | 72 | 26 | 98 | -0,498 | -0,610 | 6 Gio | 7,4 Gio | 0,169 s/jeton | 103 344 |
| K=16 question (20-21/12) | 74 | 17 | 91 | -0,548 | -0,682 | 3,2 Gio | 4,6 Gio | | |
| K=16 évolutif | 75 | 21 | 96 | -0,548 | -0,682 | 3,2 Gio | 4,6 Gio | 0,097 s/jeton | 4 743 |
| K=16 évolutif + KV N=4 | 74 | 20 | 94 | -0,548 | -0,682 | 3,2 Gio | 4,6 Gio | 0,104 s/jeton | 6 235 (1 689 jetons recalculés) |
| **K=24 proba** | 74 | **27** | **101** | -0,512 | -0,670 | 4,8 Gio | 6,2 Gio | 0,092 s/jeton | 2 |
| K=32 proba | 75 | 25 | 100 | -0,498 | -0,672 | 6,2 Gio | 7,6 Gio | 0,094 s/jeton | 16 |
| K=32 proba (20-21/12) | 75 | 25 | 100 | -0,498 | -0,672 | 5,6 Gio | 7,0 Gio | 0,120 s/jeton | 36 513 |

- **K=24 proba est le meilleur compromis** : 101/160 (référence 98), 6,2 Gio de pic, 0,092 s/jeton sur les longs, soit 1,8 fois plus rapide que tous les experts à 6 Gio de cache (0,169) et 2,1 fois plus qu'à 3,2 Gio.
- **K=32 entier (6,2 Gio)** : mêmes réponses qu'à 5,6 Gio (100/160, comme attendu), mais plus de rechargements (16 contre 36 513) : 0,094 s/jeton au lieu de 0,120. Pas mieux que K=24 en score.
- **Évolutif avec poids d'origine** : il aide maintenant à K=16 (96 contre 91 pour « question », +4 sur les longs), contrairement aux essais à poids déformés. Il reste sous K=24 fixe (101) pour moins de mémoire (4,6 contre 6,2 Gio de pic).
- **Recalcul KV N=4** : toujours aucun gain (94 contre 96 pour l'évolutif simple), conclusion du 20/12 confirmée avec les poids d'origine.
- Les écarts entre 96, 98, 100 et 101 sur 160 sont de l'ordre de quelques cas : K=24, K=32 et tous sont à égalité dans le bruit ; la différence nette est la vitesse et la mémoire.
