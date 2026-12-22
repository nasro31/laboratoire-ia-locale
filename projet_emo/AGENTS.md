# Projet EMO — modularité et routage dynamique

## Contexte

Étudier si un modèle modulaire de type EMO permet de réduire les besoins de calcul et de mémoire, puis déterminer si un changement d’experts en cours de génération améliore suffisamment les réponses pour justifier son coût. Le projet repart de zéro : ne pas supposer qu’un travail antérieur a été réalisé.

**But final (précisé par Nacer le 21/12/2026) :** faire tourner une IA puissante sur sa machine (RTX 3060 12 Go, 32 Go de RAM, SSD) en la répartissant entre carte graphique, RAM et SSD. EMO sert de banc d'essai pour la technique (garder sur la carte seulement les experts utiles, le reste en RAM ou sur SSD) ; la cible réelle est un modèle MoE plus fort que la carte seule ne peut pas contenir.

## Langue et collaboration

- Répondre en français.
- Expliquer les choix et les résultats simplement, avec des mesures reproductibles.
- Agir sans demander confirmation pour les actions routinières.
- Avant toute écriture dans le projet, annoncer le chemin exact et lire tout fichier existant qui serait remplacé.
- Ne jamais exposer de clés, jetons ou données personnelles.

## Sécurité et environnement

- Ne pas télécharger de checkpoint avant d’avoir vérifié sa taille, l’espace disque et la mémoire disponible.
- Avant tout chargement avec `trust_remote_code=True`, examiner le code distant qui sera exécuté. Préférer un environnement virtuel isolé.
- Ne pas lancer d’entraînement ni de téléchargement volumineux sans vérifier les besoins matériels et le coût.
- Commencer par l’inférence du checkpoint le plus petit qui permet de tester la sélection d’experts.

## Plan expérimental retenu

0. Vérifier que le dépôt EMO et un checkpoint approprié peuvent fonctionner sur la machine, et que les experts peuvent être restreints.
1. Préparer des cas de test vérifiables : 20 pour déboguer, puis au moins 100 pour tirer une conclusion.
2. Comparer sélection fixe et tous les experts.
3. Mesurer un oracle : meilleur sous-ensemble choisi après coup. Vérifier s’il récupère une part utile de l’écart.
4. Tester le changement en cours de réponse, sans retour arrière puis avec retour au cache KV et recalcul de N jetons.
5. Comparer l’entropie au déclenchement aléatoire à nombre de chargements égal.
6. Construire une porte dynamique uniquement si les critères de qualité, mémoire et latence fixés avant l’essai sont atteints.

Pour chaque stratégie, consigner la qualité, le temps total, la latence, la mémoire maximale, les modules chargés et les jetons recalculés. Garder les mêmes prompts et réglages entre les comparaisons.

## Prochaine étape — premier essai avec les vrais poids

Fait : faisabilité, environnement `.venv`, relecture du code, correction validée en miniature (voir `FAISABILITE.md`).

1. FAIT le 19/12 : EMO téléchargé dans `modele` (24/24 fichiers conformes, script `telecharger_emo.py`).
2. FAIT le 19/12 : copie bf16 dans `modele_bf16` (25,27 Gio, 6259 tenseurs vérifiés, script `convertir_bf16.py`). Reste 23,1 Gio sur D:. Ne pas supprimer l'original sans accord.
3. FAIT le 19/12 : vrai modèle lancé (`tests/essai_vrai_emo.py ref|saut`), correction validée sur les vrais poids, résultats dans `resultats/` et `FAISABILITE.md`. Invites variées faites (`tests/essai_varie.py`, `tests/analyse_cache.py`). Chargeur fait et validé : `tests/chargeur_experts.py` (essai : `tests/essai_chargeur.py 4`), à utiliser à la place d'Accelerate. But (a) atteint sur 6 textes. But (b) : 20 cas prêts (`evaluation/creer_cas.py`, `evaluation/evaluer.py`), référence tous experts = 12/20. FAIT le 20/12 : groupes limités (`evaluation/comparer.py`) — choisi sur la question 11-12/20 à K=16 ou 32, hasard 2-6/20, évolutif ≈ question (voir `FAISABILITE.md`). FAIT le 20/12 : jeu fixe de 100 cas (`evaluation/cas_100.jsonl`, SHA-256 dans `FAISABILITE.md` : ne plus le modifier), référence tous experts = 72/100. FAIT le 20/12 à K=16 : question 67, hasard 12, évolutif 69 (longs : étapes 16 → 20 sur 23 de la référence). FAIT le 20/12 : oracle K=16 (`comparer.py 16 oracle_ref oracle_corrige`) — oracle réf. 64, oracle corrigé 66 (longs 10/20, étapes 21/35) : sur les courts, il ne bat pas « question », l'écart vient de la taille du groupe ; sur les longs, l'évolutif capte déjà l'essentiel du gain. FAIT le 20/12 : mémoire réelle (`comparer.py ... --cache G`) — K=16 tient dans 3,2 Gio de cache (pic carte 4,6 Gio), 0 rechargement, 0,103 s/jeton contre 0,363 pour tous les experts à mémoire égale ; réponses identiques au bit près quelle que soit la taille du cache. FAIT le 20/12 : évolutif + retour au cache KV (seuil 16 experts entrés, `evolutif_kv4|kv16|kvtout`) — N=4 : 71/100, longs 10/20 (= référence), étapes 22/35, pour +4 % de temps de génération ; N=16 : 70 ; N=tout : 69. Exploratoire (2 cas d'écart, pas de progression avec N). FAIT le 20/12 : jeu figé de 60 cas longs (`evaluation/cas_longs60.jsonl`, SHA-256 dans `FAISABILITE.md`) — tous 26, question 22, évolutif 21, évolutif+KV N=4 19 : **N=4 non confirmé, le routage dynamique n'apporte pas de gain mesurable** ; à K=16, c'est la taille du groupe qui coûte des points. Étapes 5-6 (entropie, porte dynamique) suspendues sauf nouvel élément. FAIT le 20/12 : courbe selon K (question, `cas_100` + `cas_longs60`, total /160) — K=16 : 89, K=24 : 89, K=32 : 85, tous : 98 ; log-probabilité qui baisse quand K monte (anomalie, voir `FAISABILITE.md`). K=16 reste le meilleur compromis. FAIT le 20/12 : cause de l'anomalie trouvée (`evaluation/diagnostic_K.py`) — le masque -inf fausse les poids des experts (softmax sur le seul groupe) ; avec les poids d'origine, log-probabilité -0,545 / -0,518 / -0,514 à K=16/32/64 (tous -0,498). Classement au compte fragile, classement par probabilité meilleur. Toutes les stratégies masquées ont tourné avec des poids déformés. FAIT le 21/12 (00:26) : `--poids-origine` + stratégie `proba` dans `comparer.py` — **K=32 proba poids d'origine = 100/160 contre 98 pour tous** (log-prob. cas_100 -0,498, identique) ; K=16 poids d'origine 89-91. FAIT le 21/12 (09:07 → 10:17, journal `resultats/reprise_2026-12-21.log`, poids d'origine) : K=16 évolutif 96/160, évolutif+KV N=4 94 (KV toujours sans gain), **K=24 proba 101/160** (pic 6,2 Gio, 0,092 s/jeton sur les longs), K=32 proba cache 6,2 Gio 100 (0,094 s/jeton), tous à 6 Gio 98 (0,169 s/jeton). K=24 proba = meilleur compromis actuel (voir `FAISABILITE.md`). À faire ensuite : plus de cas longs pour départager K=24 / K=32 / tous (écarts de quelques cas) ; éventuellement évolutif partant de `proba` à K=24 ; étape 6 (porte dynamique) seulement si l'évolutif dépasse K fixe à mémoire égale. Ne pas dépasser ~3 Gio de budget processeur : la mémoire réservable de Windows s'épuise avant la RAM.

## Reprise

Au début de chaque séance, lire ce fichier et résumer en deux lignes l’objectif du projet et la prochaine étape. Mettre à jour la section « Prochaine étape » et noter les résultats vérifiés à la fin de chaque séance.
