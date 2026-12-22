# Échecs réels de Qwen4 — à remplir au fil de l'usage

But : garder les VRAIS ratés de Qwen4 sur les tâches de Nacer. Si des échecs reviennent souvent, on les rejoue
avec `xhigh`, puis avec Q5_K_M, pour voir si ça les corrige (voir `RESULTATS.md`).

Règle : une ligne par échec, sans secret (pas de mot de passe, clé, jeton ni donnée personnelle).

| Date | Tâche (ce que j'ai demandé) | Réponse obtenue (résumé) | Réponse attendue | Réglage (high / xhigh, brouillon) | Rejoué ? résultat |
|---|---|---|---|---|---|
| | | | | | |

## Déjà observé pendant les tests du 21/12/2026
- Problème de maths difficile (entiers n ≤ 200 tels que n²+n+41 n'est pas premier) : en `high` comme en `xhigh`, réflexion jusqu'à la limite de 30 000 jetons (~11 min) **sans répondre**. À éviter : lui demander des recherches exhaustives longues ; préférer « écris un programme qui… ».
- Français (5 tâches) : une phrase de trop sur une consigne « 4 phrases maximum », une faute de frappe (« agaver »), une variante de traduction sans sens.
