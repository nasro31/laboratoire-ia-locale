# Laboratoire IA locale

Faire tourner une IA puissante sur un PC de bureau ordinaire, en répartissant le modèle entre carte graphique, RAM et SSD.

**Machine de test :** RTX 3060 12 Go · Ryzen 5 5600 (sans puce graphique intégrée) · 32 Go de RAM · SSD NVMe · Windows 11.

## Contenu

| Dossier | Ce que c'est | Résultat principal |
|---|---|---|
| [`projet_emo/`](projet_emo/) | Modèle à experts EMO : garder sur la carte seulement les experts utiles, changer d'experts en cours de réponse | 24 experts par couche ≈ tous les experts (101 contre 98 / 160) — **écart dans la marge d'erreur (±12)**. Le changement d'experts en cours de réponse n'apporte pas de gain mesurable. |
| [`projet_qwen4/`](projet_qwen4/) | Qwen4-35B-A3B (IQ4_XS) sur llama.cpp, experts en RAM, brouillon MTP | 19/19 contre 18/19 pour Qwen3.6, **~10× plus rapide en pratique** (réflexion plus courte), 46,7 jetons/s avec brouillon 1. Voir [`RESULTATS.md`](projet_qwen4/RESULTATS.md). |
| [`dsh-outils-demande/`](dsh-outils-demande/) | Greffon pour DeepSeek Harness 0.2.2 : cache les outils rares, le modèle les active lui-même (`activer_outils`) | 91 → 20 outils envoyés ; une question simple passe de ~80 k à ~44 k jetons. |
| [`harnais/profil_qwen4/`](harnais/profil_qwen4/) | Profil DeepSeek Harness séparé et allégé pour un modèle local (module officiel `dsh-llm-pi-ai`) | ~3 100 jetons au départ ; 3/3 tâches réussies, comme DeepSeek Flash. |

## Points utiles pour d'autres

- **`--n-cpu-moe` :** avec Qwen 35B-A3B sur 12 Go, en dessous de ~18 couches d'experts en RAM la carte déborde et la vitesse s'effondre (17 au lieu de 45 jetons/s).
- **Brouillon MTP :** +13 % avec 1 jeton de brouillon (84 % acceptés), +25 % avec 2.
- **Mémoire en mode agent (48 k de contexte) :** la RAM disponible tombe pendant la lecture d'un long contexte ; ce n'est pas le fichier du modèle (constant à 7,3 Go) mais la mémoire privée de llama-server. Réglage stable trouvé : `-c 48000 --cache-ram 0 --ctx-checkpoints 4 -ctk q8_0 -ctv q8_0 --n-cpu-moe 25`.
- **Bac à sable de DeepSeek Harness sur un disque secondaire :** il échoue (`SetNamedSecurityInfoW failed (Win32 5)`) car il doit poser une étiquette « Low » qui exige WRITE_OWNER ; sur un disque où l'utilisateur n'a que « Modifier », c'est refusé. Correction limitée à un dossier : `icacls "<dossier>" /grant "<utilisateur>:(OI)(CI)F"` (sauvegarder avant avec `icacls ... /save ... /T`).
- **Lancer llama-server depuis un script :** ne pas capturer sa sortie par un tuyau ; il hérite des poignées et bloque le script appelant.

## Limites

- Petits jeux de tests (24 tâches pour Qwen4, 160 cas pour EMO) : les écarts de 1 à 3 cas ne sont pas significatifs.
- Les modèles, binaires llama.cpp et journaux ne sont pas inclus (voir `.gitignore`).
- Les chemins des scripts (`D:\...`) correspondent à la machine de test.
- Fichiers non inclus dont certains scripts ont besoin : `consignes.json` (consignes d'une session réelle du harnais, utilisé par `projet_qwen4/lecture_longue.py` : à remplacer par n'importe quel long texte) et `hooks-gardefous.json` (garde-fou personnel référencé par `harnais/profil_qwen4/cordis.patch.yml` : retirer ce bloc ou pointer vers le vôtre).
- `projet_qwen4/essai_harnais/` : fichiers de test inventés (le club photo et « Karim » sont fictifs).

## Attention : modèle par défaut du profil

Dans DeepSeek Harness, choisir un autre modèle dans le menu **réécrit le modèle par défaut** du profil (`agent-default-model` dans `cordis.patch.yml`). Après un essai avec DeepSeek, le profil « local » envoyait ses requêtes à DeepSeek. Vérifiez que `provider: qwen4-local` est toujours en place avant de travailler sur des données privées.

## Licences

- `projet_emo/tests/emo_src/` et `projet_emo/tests/bloc_emo_original.py` : code d'origine (HuggingFace / allenai `Emo_1b14b_1T`), sous licence Apache 2.0 — texte complet dans `projet_emo/tests/LICENSE-APACHE-2.0.txt`, en-têtes d'origine conservés.
- Le reste : © 2026 nasro31, sous licence MIT (voir `LICENSE`).
