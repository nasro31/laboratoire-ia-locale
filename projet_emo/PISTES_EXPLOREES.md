# Pistes explorées — projet EMO

Dernière mise à jour : 2026-12-21

Cette fiche résume les essais rapportés dans le projet. Les chiffres viennent des résultats consignés dans `FAISABILITE.md` et `resultats/`; ils décrivent les essais réalisés, pas une garantie de performance générale.

## But du projet

Faire tourner localement une IA puissante sur la machine de Nacer (RTX 3060 12 Go, 32 Go de RAM, SSD C: et D:, disques F: et H: mécaniques) en la répartissant entre carte graphique, RAM et SSD : garder sur la carte seulement les experts utiles, le reste en RAM ou sur SSD. EMO (`allenai/Emo_1b14b_1T` : 14 milliards de paramètres, environ 1 milliard actifs par jeton, 128 experts par couche) sert de banc d'essai pour la technique ; la cible réelle est un modèle MoE plus fort que la carte seule ne peut pas contenir.

## Conclusion à retenir (21/12/2026)

- **La technique marche :** avec 24 experts sur 128 par couche, classés par probabilité et avec les poids d'origine, EMO fait 101/160 contre 98/160 avec tous les experts — **égalité statistique** (marge d'erreur ≈ ±12 sur 160) : pas de perte visible, pas un gain — avec 6,2 Gio de pic sur la carte et 1,8 fois plus vite que tous les experts à mémoire comparable.
- **EMO lui-même est faible :** 55 des 62 erreurs de la référence sont aussi faites avec 24 experts ; ce sont surtout des raisonnements longs (44 sur 62). C'est une limite de puissance du modèle, pas de mémoire.
- **Le routage dynamique n'apporte rien de décisif :** l'évolutif aide un peu à 16 experts, mais reste sous un groupe fixe de 24 ; le recalcul du cache KV n'apporte aucun gain.
- **Erreur à éviter :** masquer les experts exclus avant le softmax déforme les poids des experts gardés. Il faut garder les poids calculés sur tous les experts (option `--poids-origine`). Tous les essais à groupe limité faits avant le 21/12 00:00 avaient ce défaut.

## Pistes testées

### 1. Modèle complet réparti entre GPU, RAM et SSD

- **Idée :** charger EMO bf16 avec la répartition automatique, en déchargeant une partie des poids sur SSD.
- **Résultat :** le vrai modèle EMO a fonctionné sur le PC, mais à environ 34 s par jeton.

### 2. Sauter les experts qui ne reçoivent aucun jeton

- **Résultat :** sorties identiques au bit près ; environ 34 s → 1,8–1,9 s par jeton.

### 3. Chargeur avec cache d'experts sur la carte

- **Idée :** garder les experts fréquents sur la carte, charger les autres à la demande depuis la RAM.
- **Résultat :** environ 0,13 s par jeton avec un cache de 4 Gio ; sorties identiques quelle que soit la taille du cache (la taille ne change que la vitesse).

### 4. Groupe fixe de K experts par couche choisi d'après la question

- **Jeux de mesure figés :** `cas_100` (100 cas) et `cas_longs60` (60 problèmes longs), soit 160 cas. Référence tous experts : 72 + 26 = 98/160.
- **Avec les poids déformés (avant correction) :** K=16 : 89/160 ; K=24 : 89 ; K=32 : 85. Le hasard : 12/100.
- **Avec les poids d'origine :** K=16 question : 91/160 ; K=24 proba : **101/160** ; K=32 proba : 100/160.
- **Mémoire et vitesse réelles (problèmes longs) :** K=16 : pic carte 4,6 Gio, environ 0,10 s/jeton ; K=24 : 6,2 Gio, 0,092 s/jeton, aucun rechargement ; K=32 : 7,6 Gio, 0,094 s/jeton ; tous les experts : 0,192 s/jeton à 3,2 Gio de cache, 0,169 s/jeton à 6 Gio.
- **Coût connu :** le choix du groupe demande d'abord un passage de la question avec le routeur libre.

### 5. Routage évolutif pendant la réponse

- **Idée :** recalculer le groupe d'experts après chaque jeton généré.
- **Poids déformés :** 69/100 ; sur 60 longs, 21 contre 22 pour le groupe fixe.
- **Poids d'origine (21/12) :** K=16 évolutif 96/160 contre 91 pour le groupe fixe K=16 ; reste sous K=24 fixe (101).

### 6. Évolutif + retour au cache KV (recalcul des N derniers jetons)

- **Poids déformés :** N=4 : 71/100, mais non confirmé sur 60 longs (19 contre 21 pour l'évolutif simple).
- **Poids d'origine (21/12) :** N=4 : 94/160 contre 96 pour l'évolutif simple. **Piste abandonnée.**

### 7. Oracle choisi après coup

- **Résultat (poids déformés) :** oracle de référence 64/100, oracle corrigé 66/100. Il ne bat pas le groupe choisi sur la question ; l'écart venait de la taille du groupe, pas du choix des experts.

### 8. Diagnostic de l'anomalie « plus d'experts = moins bien » (20/12)

- **Constat :** avec les poids déformés, la log-probabilité baissait quand K montait.
- **Cause :** le masque recalculait le poids de chaque expert sur le seul groupe. Avec les poids d'origine : -0,545 / -0,518 / -0,514 à K=16/32/64 (référence -0,498).
- **Cause secondaire :** une question courte n'utilise qu'environ 31 experts par couche ; au-delà, le classement au compte départage au hasard. Le classement par probabilité fait mieux.

## Autres modèles open source essayés

- Nacer a essayé plusieurs IA open source pour voir lesquelles pouvaient tourner sur son PC. Aucune n'a été retenue (LLM local supprimé les 05–06/12 ; voir `D:\MemoirePartagee\journal\2026-12.md`, audit du 20/12).

## Limites

- 160 cas en anglais : les écarts de 98, 100 et 101 sur 160 tiennent à quelques cas ; K=24, K=32 et tous sont à égalité dans le bruit.
- Démarrage à froid depuis SSD et longues conversations non caractérisés.
- Les essais utilisent la RTX 3060 : approche hybride, pas sans GPU.

## Prochaine étape proposée

Appliquer la technique à un modèle MoE plus fort, trop gros pour la carte seule, d'environ 30 milliards de paramètres avec quelques milliards actifs par jeton (par exemple de la classe Qwen3-30B-A3B en version compressée, environ 18 Go) :
1. Mesurer d'abord une base simple : attention sur la carte, experts en RAM (llama.cpp).
2. Puis voir si un cache des experts fréquents sur la carte (comme validé avec EMO) fait mieux.
3. Stocker le modèle sur un SSD (C: ou D:), pas sur F: ou H: (disques mécaniques).

## Ce qui existe déjà ailleurs (recherche du 21/12/2026)

- **llama.cpp (branche master) a déjà le principe intégré** : cache des experts les plus utilisés sur la carte, le reste en RAM ; doc `docs/moe-cache.md`. Options : `--moe-cache-mib N` (taille du cache sur la carte), `--moe-cache-fit` (règle tout seul selon la mémoire libre), avec `-cmoe` / `-ncmoe` (experts en RAM). Modèles plus gros que la RAM : lecture directe depuis le disque (variable `LLAMA_MOE_CACHE_DIRECT_IO`), prise en charge sous Windows + CUDA. Aucun chiffre de vitesse dans la doc. Non vérifié sur la machine.
- **Lecture des experts depuis le SSD, version complète** : PR llama.cpp #25294 (`--moe-stream`, `--moe-stream-cache`), encore ouverte, pensée surtout pour Linux/Mac. Chiffres de l'auteur : modèle de 254 Go sur 128 Go de mémoire, environ 2 mots/s, 73-79 % des experts trouvés dans le cache. La vitesse dépend surtout du SSD.
- **gpt-oss 120B avec 32 Go de RAM** : forum llama.cpp (discussion #15396) : un utilisateur dit que 32 Go ne suffisaient pas de façon fiable et qu'il est passé à 64 Go ; un autre annonce 26 mots/s avec environ 70 Go de RAM. Pas de mesure trouvée pour carte 12 Go + 32 Go + SSD.
- **Projets GitHub voisins (un seul auteur, chiffres à vérifier)** : `carl0sfelipe/moe-anywhere` (cache + préchargement, 55 contre 45 mots/s avec cache), `yalun753/moe-l2` (experts en RAM, experts chauds sur la carte), `AlexChen31337/qwen35-moe-offload` (Qwen 35B-A3B sur carte 8 Go + 16 Go de RAM, experts lus depuis un SSD NVMe, 10 mots/s), `EfficientMoE/MoE-Infinity` (bibliothèque, conseille 16 Go de carte).
- **Gain réel ? (21/12)** : d'après Artificial Analysis, gpt-oss-120b (indice 12) est **sous** Qwen3.6-35B-A3B (indice 18-19), que Nacer a déjà fait tourner à 41 t/s sans SSD ; gpt-oss-120b ne mène qu'en raisonnement/maths. Le passage au SSD n'apporte donc pas de gain de puissance avec les modèles disponibles. Qwen4-35B-A3B (annoncé le 04/12/2026) : existence à confirmer sur la fiche officielle (sources contradictoires).
- **Conséquence** : pas besoin de recoder le chargeur d'EMO ; tester directement llama.cpp avec `--moe-cache-fit` sur un modèle plus gros que carte + RAM, en vérifiant d'abord que le SSD est NVMe.
## Ce qui a été gardé (ménage du 21/12/2026)

Les modèles téléchargés et l'environnement Python ont été supprimés pour libérer D:. Restent : les fiches (`AGENTS.md`, `FAISABILITE.md`, cette fiche), les scripts (`evaluation/`, `tests/`, `*.py`), les jeux de cas figés et tous les résultats (`resultats/`). Pour refaire un essai : `python telecharger_emo.py` (environ 54 Go), puis `python convertir_bf16.py`.

## Fichiers de référence

- `FAISABILITE.md` — détails, mesures et limites, séance par séance.
- `AGENTS.md` — consignes et prochaine étape du projet.
- `evaluation/cas_100.jsonl`, `evaluation/cas_longs60.jsonl` — jeux figés (empreintes SHA-256 dans `FAISABILITE.md`).
- `evaluation/comparer.py` — comparaisons des stratégies ; `evaluation/diagnostic_K.py` — diagnostic des poids.
- `resultats/` — tous les résultats JSON et journaux.


## Prochain test prévu (21/12/2026, soir) — Qwen4-35B-A3B
- **Correction** : les scores EMO (96 / 98 / 100 / 101 sur 160) sont **à égalité** (marge ±12). Conclusion juste : « moins d'experts = pas de perte visible », pas « 24 experts font mieux ».
- But réel de Nacer : **expérimenter** et faire tourner une IA locale puissante (GPU + RAM + SSD).
- Candidat : **Qwen4-35B-A3B** (officiel, Qwen, 08/12). Fichiers : `unsloth/Qwen4-35B-A3B-GGUF` UD-IQ4_XS (20,5 Go + table 11,5 Go laissable sur SSD), brouillon `MTP/mtp-Qwen4-35B-A3B-Q4_K.gguf` (1,6 Go). llama.cpp Windows CUDA récent (b13584 au 21/12). Fichiers publiés après le 07/12 obligatoires (module MTP changé).
- Plan : même llama.cpp pour Qwen3.6 et Qwen4 ; Qwen4 sans MTP, puis brouillon 1 et 2 ; toujours fixer `-c` ; couper la dictée Whisper (3,9 Go de carte) pendant les mesures ; 20-30 vraies tâches (français, code, raisonnement, agent).
- **Critère d'arrêt** : garder Qwen4 seulement s'il fait clairement mieux que Qwen3.6 sur ces tâches sans être pénible (repère 35-40 jetons/s). Sinon : rester sur les API, pas de REAP ni de plus gros modèles.
- Abandonné : Ling-3.2 (65-70 Go en Q4, trop gros).
- Téléchargements à faire (accord de Nacer requis) : ~34 Go (+~21 Go si Qwen3.6 doit être retéléchargé).
- **Test fait le 21/12 au soir** : Qwen4 19/19 contre Qwen3.6 18/19 (auto), même vitesse (~41-47 t/s), mais Qwen4 répond ~10× plus vite en pratique (réflexion courte : 2,7 min contre 26 min pour les 24 tâches). Français légèrement moins soigné (5 exemples). Recommandation : Qwen4 + brouillon MTP 1. Détails : `D:\Projet_Qwen4\RESULTATS.md`.
