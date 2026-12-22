# Qwen4-35B-A3B contre Qwen3.6-35B-A3B — 21/12/2026

Machine : RTX 3060 12 Go, 32 Go RAM, Ryzen 5 5600. llama.cpp b13584 (CUDA 13.5), `-c 32768 -np 1 -fa on --jinja`, réflexion activée (défaut du modèle), température 0,6, plafond 12 000 jetons.
Fichiers : Qwen3.6 `UD-IQ4_XS` (17,7 Go) ; Qwen4 `UD-IQ4_XS` (20,5 Go + table 11,5 Go lue depuis le SSD), brouillon `mtp-…-Q4_K` (1,6 Go).

## Réglage des experts en RAM (`--n-cpu-moe`)
- Qwen3.6 : 12-15 = la carte DÉBORDE (16-19 t/s) ; **18 = 46,5 t/s** (bench) ; serveur à 19.
- Qwen4 : 19-22 ≈ 43-45 t/s ; 17 = mémoire insuffisante ; serveur à 23 (25 avec brouillon).

## Résultats (24 tâches : 19 notées automatiquement + 5 en français notées à la main)
| Configuration | Auto | Vitesse médiane | Temps total 24 tâches | Jetons écrits |
|---|---|---|---|---|
| Qwen3.6 | 18/19 | 43,6 t/s | **26,2 min** | 68 116 |
| Qwen4 sans brouillon | **19/19** | 41,2 t/s | **2,7 min** | 6 062 |
| Qwen4 + brouillon 1 | **19/19** | 46,7 t/s | 2,9 min | 7 312 (acceptés 84 %) |
| Qwen4 + brouillon 2 | 18/19 | **51,3 t/s** | 2,6 min | 6 843 (acceptés 74 %) |

- Échec Qwen3.6 : code4 (correction triviale) — a réfléchi 12 000 jetons sans conclure.
- Échec Qwen4 brouillon 2 : code1 — probablement le hasard (température 0,6), le brouillon ne change pas la qualité en théorie.
- Différence majeure : Qwen4 réfléchit 10× moins longtemps pour le même résultat ⇒ réponses 10× plus rapides en pratique.

## Français (5 tâches, notation à l'aveugle par Claude)
Qwen3.6 3 · Qwen4 1 · égalité 1.
- fr1 (corriger un message dicté) : **Qwen4** (« Homebrew Channel » juste ; Qwen3.6 a écrit « bouquet Home »).
- fr2 (expliquer la RAM en 4 phrases) : Qwen3.6 (Qwen4 en a fait 5).
- fr3 (courriel) : Qwen3.6 (Qwen4 : faute « agaver »).
- fr4 (résumé) : égalité.
- fr6 (traduction) : Qwen3.6 (une variante de Qwen4 n'a pas de sens).
Échantillon trop petit pour conclure : écarts légers.

## Verdict (critère fixé avant le test)
« Garder Qwen4 s'il fait clairement mieux sans être pénible (repère 35-40 t/s) » :
- Qualité automatique : égale ou un peu mieux (19/19 contre 18/19).
- Usage réel : **nettement mieux** — même travail en ~3 min au lieu de ~26 min.
- Français : un peu moins soigné sur 5 exemples, mais meilleur sur la correction de dictée.
- **Recommandation : garder Qwen4 + brouillon 1** (46,7 t/s, 19/19). Brouillon 2 plus rapide (51 t/s) à revérifier.

Commande retenue :
```
D:\Projet_Qwen4\llama\llama-server.exe -m D:\Projet_Qwen4\modeles\qwen4\UD-IQ4_XS\Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf -md D:\Projet_Qwen4\modeles\qwen4\MTP\mtp-Qwen4-35B-A3B-Q4_K.gguf --spec-type draft-mtp --spec-draft-n-max 1 -c 32768 -np 1 -ngl 99 --n-cpu-moe 25 -fa on --jinja --port 8091 --host 127.0.0.1 -t 6
```
Données brutes : `resultats\*.json` ; clé de la notation à l'aveugle : `resultats\cle_aveugle.json` (X = Qwen3.6, Y = Qwen4).

## Réflexion high (défaut) contre xhigh — 21/12/2026, 20 h
- Vérifié dans le modèle de conversation : sans réglage, la réflexion est **high**. Le test de 24 tâches tournait donc en high.
- 6 tâches les plus dures (code1, code4, code5, code6, rai2, rai6) × 3, plafond 24 000 jetons, brouillon 1, vision chargée (`mmproj-F16`, 0,9 Go) :
  - high : **18/18**, 10,0 s par réponse, 448 jetons en moyenne, médiane 49,6 t/s.
  - xhigh : **18/18**, 10,9 s par réponse, 453 jetons, médiane 45,4 t/s.
- Aucune différence de qualité visible : ces tâches sont trop faciles pour Qwen4. xhigh ne coûte presque rien ici.
- Mémoire pendant le fonctionnement : carte 11,9 / 12,3 Go ; RAM « libre » 0,4 / 31,9 Go (le fichier du modèle remplit le cache de Windows).
- Décision : **pas de Q5_K_M** (aucun échec à corriger). Garder IQ4_XS + brouillon 1 + vision.

## Vérifications du 21/12/2026, 21 h
- `xhigh` est bien appliqué : le modèle de conversation ajoute « Reasoning effort is set to xhigh » (vérifié via `/apply-template`). `low` raccourcit vraiment la réflexion (270 caractères contre ~470 en high).
- Problème moyen (1 à 1000, divisibles par 3 ou 5 mais pas par 7 ; attendu 401) : high 463 et 488 caractères de réflexion, xhigh 444 et 517 ; 4/4 justes, ~13 s. **xhigh ne réfléchit pas plus que high** sur ce genre de problème.
- Problème très dur (n²+n+41) : high et xhigh vont tous deux jusqu'à 30 000 jetons sans répondre.
- RAM « Disponible » (Windows) pendant le fonctionnement : 1,7 à 1,9 Go avec ChatGPT et Chrome ouverts ; 4,3 à 5,9 Go après fermeture de Chrome (ChatGPT encore actif dans la zone de notification, ~1,9 Go).
- `--n-cpu-moe` : 25 → carte 11,7 Go, 43-46 t/s ; 27 → mêmes vitesses (41-46 t/s) ; 29 → carte 11,1 Go (−0,7 Go) mais 35-37 t/s (−20 %). Mesures de carte bruitées (±0,2 Go). **Garder 25** (ou 27 si on veut un peu plus de RAM pour la carte).
- Qwen3.6 a passé les mêmes 24 tâches : 18/19 en automatique (26,2 min), 3 victoires sur 5 en français.

## Qwen4 dans le harnais DSH — mesures préalables (21/12/2026, 22 h)
- Consignes du harnais au départ (session réelle, tokeniseur Qwen4) : système 1 272 + mémoire/compétences/message 9 310 + 20 outils 8 018 = **~18 600 jetons**.
- Serveur `-c 65536` : carte 11,9 Go ; RAM disponible 10,0 Go au chargement, **0,2 Go** après lecture de longs contextes (ChatGPT et Chrome ouverts).
- Lecture du contexte : ~300 jetons/s à 18,6 k (**~60 s avant la 1re réponse**, puis cache) ; ~460 j/s à 32 k. Écriture : 35,6 j/s à 18,6 k, 33,7 j/s à 32 k.
- Essai à ~55 k non mesuré (mon texte dépassait 65 536 jetons : erreur 400).
- Branchement possible : plugin `@deepseek-ai/dsh-llm-pi-ai` (route `openai-completions`, baseURL `http://127.0.0.1:8091/v1`, en-tête Authorization factice car pi-ai exige une clé). Non installé à ce jour.

## Profil harnais « qwen4 » — mesure RAM (21/12/2026, 22 h 45)
- ChatGPT et Chrome fermés (reste le service codex-windows-sandbox, 23 Mo). Serveur `-c 65536 --cache-ram 1024`, n-cpu-moe 25.
- RAM disponible : **11,8 Go au repos** → **1,3 Go après une lecture de 55 000 jetons** (1,2 Go 10 s plus tard). Seuil fixé par Nacer : 2 Go → **test arrêté**.
- llama-server : 15,3 Go de mémoire privée, 23,5 Go d'ensemble de travail.
- Lecture 55 k : 326 j/s (169 s) ; écriture 23,3 j/s.
- Pistes non testées : cache KV compressé (`-ctk q8_0 -ctv q8_0`) pour libérer de la carte et remonter des experts dessus ; contexte 48 k ; `--cache-ram 0`.

## Diagnostic et essais A / B (21/12/2026, 23 h)
| Réglage | Privé repos → après lecture | Fichier modèle | RAM dispo après lecture | Fichier d'échange | Écriture |
|---|---|---|---|---|---|
| 64 k, cache-ram 1024, lecture 55 k | 14,6 → 15,3 Go | 7,3 Go (stable) | **1,4 Go** | 3,6 → 3,7 Go | 27 j/s |
| A : 48 k, cache-ram 0, ctx-checkpoints 4, lecture 30 k ×3 | 14,1 → 14,9 Go | 7,3 Go | **1,9 Go** | stable | 28-32 j/s |
| B : A + KV q8_0, 25 experts en RAM, lecture 30 k ×3 | 13,6 → 14,3 Go | 7,3 Go | **2,4 Go** ✅ | stable | 29-30 j/s |
| B avec 22 experts en RAM | 14,8 Go au repos | — | 10,7 Go au repos | — | **23 j/s** (carte pleine) |
- La baisse de RAM ne vient PAS du fichier du modèle (7,3 Go, constant) : la mémoire privée de llama-server devient résidente pendant la lecture.
- Mémoire stable d'un message à l'autre (pas de fuite) ; fichier d'échange stable.
- Config retenue pour le harnais : `-c 48000 --cache-ram 0 --ctx-checkpoints 4 -ctk q8_0 -ctv q8_0 --n-cpu-moe 25`. Profil qwen4 : contextWindow 48 000, maxTokens 8 000.

## Droits du dossier d'essai (21/12/2026, 23 h 15)
- Cause de l'échec de la protection : le bac à sable du harnais pose une étiquette « Low » (SACL) qui exige WRITE_OWNER ; sur D:, Phoenix n'a que « Modifier » (hérité de D:\). Testé : refusé sur un dossier neuf de D:, accepté sous C:\Users\Phoenix.
- Correction appliquée, sur ce seul dossier : `icacls "D:\Projet_Qwen4\essai_harnais" /grant "Phoenix:(OI)(CI)F"`.
- Sauvegarde : `D:\Projet_Qwen4\acl_essai_harnais_avant.txt` (`icacls ... /save ... /T`, 6 éléments).
- **Retour en arrière** (retire aussi les ajouts du bac à sable) :
  `icacls "D:\Projet_Qwen4" /restore "D:\Projet_Qwen4\acl_essai_harnais_avant.txt"`

## Qwen4 dans le harnais (profil qwen4, port 3091) contre DeepSeek Flash — 21/12/2026, 23 h 30
Même profil allégé (8 outils, ~3 100 jetons au départ : système 975 + outils 1 949 + message), même dossier, fichiers d'origine restaurés entre les deux.
| Tâche | Qwen4 local | DeepSeek V4.1 Flash (High) |
|---|---|---|
| 1. Lire et résumer | ✅ 21 s, 1 lecture | ✅ 5 s, glob + lecture |
| 2. Corriger le script | ✅ bogue trouvé, corrigé, tests passent (vérifié) | ✅ idem (vérifié) ; explication fausse (« 85 » au lieu de 56,67) |
| 3. Créer et relire | ✅ 7 s (sans retour à la ligne final) | ✅ 3 s |
| Erreurs d'outils du modèle | 0 | 0 |
| Échec du bac à sable (harnais) | 1 | 1 |
| Interventions de Nacer | 1 (autoriser la commande) | 1 (idem) |
| Vitesse | ~37 j/s | ~300 j/s |
- Tâche 2 : 3 min 14 s (Qwen4) et 1 min 28 s (DeepSeek), surtout le temps d'attente de l'autorisation relayée.
- Protection après correction des droits : écrire dans le dossier ✅ ; créer un fichier dans D:\Projet_Qwen4 ❌ refusé ✅ ; lire hors du dossier : permis ; Internet : bloqué.
- Raccourcis : « Qwen4 harnais » (modèle 48 k + harnais 3091, prêt en ~28 s) et « Tout arreter Qwen4 » (8091 + 3091, DeepSeek 3080 vérifié intact).
