# -*- coding: utf-8 -*-
"""24 taches de test (21/12/2026) : francais, code, raisonnement, agent.

Chaque tache : id, categorie, messages, et un controle automatique quand c'est possible.
- "attendu"  : sous-chaines dont UNE doit apparaitre dans la reponse finale (insensible a la casse)
- "code"     : code Python de test execute contre la fonction extraite de la reponse
- "outil"    : nom d'outil attendu (+ arguments attendus) pour les taches d'agent
- sans controle : note manuelle (francais) — notee a l'aveugle ensuite.
"""

OUTILS = [
    {"type": "function", "function": {
        "name": "meteo", "description": "Donne la meteo actuelle d'une ville.",
        "parameters": {"type": "object", "properties": {"ville": {"type": "string"}}, "required": ["ville"]}}},
    {"type": "function", "function": {
        "name": "lire_fichier", "description": "Lit un fichier texte sur le disque et renvoie son contenu.",
        "parameters": {"type": "object", "properties": {"chemin": {"type": "string"}}, "required": ["chemin"]}}},
    {"type": "function", "function": {
        "name": "executer_powershell", "description": "Execute une commande PowerShell et renvoie la sortie.",
        "parameters": {"type": "object", "properties": {"commande": {"type": "string"}}, "required": ["commande"]}}},
    {"type": "function", "function": {
        "name": "envoyer_courriel", "description": "Envoie un courriel.",
        "parameters": {"type": "object", "properties": {
            "destinataire": {"type": "string"}, "sujet": {"type": "string"}, "corps": {"type": "string"}},
            "required": ["destinataire", "sujet", "corps"]}}},
    {"type": "function", "function": {
        "name": "calculer", "description": "Evalue une expression mathematique.",
        "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}}},
]

def u(texte):
    return [{"role": "user", "content": texte}]

TACHES = [
    # ---------- Francais (note manuelle, sauf indication) ----------
    {"id": "fr1", "cat": "francais", "messages": u(
        "Corrige ce message dicte, garde le sens, reponds seulement avec le texte corrige : "
        "« bonjour je voudrais savoir si la tele lg et toujours rooter apres la mise a jour de hier "
        "parce que home brou channel ne demarre plus et sa fait deux fois que je redemarre »")},
    {"id": "fr2", "cat": "francais", "messages": u(
        "Explique a quelqu'un qui n'est pas informaticien, en 4 phrases maximum, ce qu'est la memoire vive (RAM) "
        "et pourquoi un ordinateur ralentit quand elle est pleine.")},
    {"id": "fr3", "cat": "francais", "messages": u(
        "Ecris un courriel court et poli a un proprietaire pour signaler une fuite d'eau sous l'evier de la cuisine, "
        "et demander une intervention cette semaine. Tutoiement interdit.")},
    {"id": "fr4", "cat": "francais", "messages": u(
        "Resume en 3 puces maximum : La mise a jour de l'application a introduit un mode hors ligne, mais elle "
        "consomme davantage de batterie. Les utilisateurs signalent aussi que la synchronisation des photos est "
        "plus lente. L'equipe promet un correctif d'ici deux semaines et recommande de desactiver la synchronisation "
        "automatique en attendant.")},
    {"id": "fr5", "cat": "francais", "attendu": ["ottawa"], "messages": u(
        "Quelle est la capitale du Canada ? Reponds en un mot.")},
    {"id": "fr6", "cat": "francais", "messages": u(
        "Traduis en francais naturel (pas mot a mot) : \"I'd rather sleep on it before making a call, "
        "but don't let me drag my feet.\"")},

    # ---------- Code (controle automatique) ----------
    {"id": "code1", "cat": "code", "messages": u(
        "Ecris une fonction Python `secondes(texte)` qui convertit une duree comme '1h30m', '45m', '2h', '90s', "
        "'1h2m3s' en nombre total de secondes (int). Donne uniquement le code dans un bloc ```python."),
     "code": "assert secondes('1h30m')==5400\nassert secondes('45m')==2700\nassert secondes('2h')==7200\n"
             "assert secondes('90s')==90\nassert secondes('1h2m3s')==3723"},
    {"id": "code2", "cat": "code", "messages": u(
        "Ecris une fonction Python `romain(n)` qui convertit un entier de 1 a 3999 en chiffres romains. "
        "Uniquement le code dans un bloc ```python."),
     "code": "assert romain(4)=='IV'\nassert romain(9)=='IX'\nassert romain(14)=='XIV'\nassert romain(1994)=='MCMXCIV'\n"
             "assert romain(3999)=='MMMCMXCIX'"},
    {"id": "code3", "cat": "code", "messages": u(
        "Ecris une fonction Python `sans_doublons(liste)` qui retire les doublons en GARDANT l'ordre de premiere "
        "apparition. Uniquement le code dans un bloc ```python."),
     "code": "assert sans_doublons([3,1,3,2,1])==[3,1,2]\nassert sans_doublons([])==[]\nassert sans_doublons(['a','a'])==['a']"},
    {"id": "code4", "cat": "code", "messages": u(
        "Cette fonction doit renvoyer la moyenne d'une liste, et 0 pour une liste vide, mais elle plante. "
        "Corrige-la et donne uniquement le code corrige dans un bloc ```python.\n\n"
        "def moyenne(l):\n    return sum(l) / len(l)"),
     "code": "assert moyenne([2,4])==3\nassert moyenne([])==0\nassert moyenne([5])==5"},
    {"id": "code5", "cat": "code", "messages": u(
        "Ecris une fonction Python `parenthesage(s)` qui renvoie True si les parentheses (), crochets [] et "
        "accolades {} de s sont correctement equilibres et imbriques, sinon False. Uniquement le code dans un "
        "bloc ```python."),
     "code": "assert parenthesage('([]{})')\nassert not parenthesage('([)]')\nassert parenthesage('')\n"
             "assert not parenthesage('((')\nassert parenthesage('a(b)c')"},
    {"id": "code6", "cat": "code", "messages": u(
        "Ecris une fonction Python `fusion(intervalles)` qui fusionne des intervalles qui se chevauchent ou se "
        "touchent, ex. [[1,3],[2,6],[8,10]] -> [[1,6],[8,10]]. Renvoie une liste de listes triee. "
        "Uniquement le code dans un bloc ```python."),
     "code": "assert fusion([[1,3],[2,6],[8,10]])==[[1,6],[8,10]]\nassert fusion([[1,4],[4,5]])==[[1,5]]\n"
             "assert fusion([])==[]\nassert fusion([[5,6],[1,2]])==[[1,2],[5,6]]"},

    # ---------- Raisonnement (reponse attendue) ----------
    {"id": "rai1", "cat": "raisonnement", "messages": u(
        "Un fermier a 17 moutons. Tous sauf 9 meurent. Combien lui en reste-t-il ? Termine par 'Reponse : <nombre>'."),
     "attendu": ["reponse : 9", "réponse : 9", "reponse: 9", "réponse: 9", "**9**"]},
    {"id": "rai2", "cat": "raisonnement", "messages": u(
        "Une batte et une balle coutent 1,10 $ au total. La batte coute 1,00 $ de plus que la balle. "
        "Combien coute la balle, en cents ? Termine par 'Reponse : <nombre> cents'."),
     "attendu": ["5 cents", "5 cent", "0,05", "0.05"]},
    {"id": "rai3", "cat": "raisonnement", "messages": u(
        "Si 5 machines font 5 pieces en 5 minutes, combien de minutes faut-il a 100 machines pour faire 100 pieces ? "
        "Termine par 'Reponse : <nombre>'."),
     "attendu": ["reponse : 5", "réponse : 5", "reponse: 5", "réponse: 5", "**5**"]},
    {"id": "rai4", "cat": "raisonnement", "messages": u(
        "Un train part a 14 h 40 et le trajet dure 2 h 35. A quelle heure arrive-t-il ? Termine par 'Reponse : HH h MM'."),
     "attendu": ["17 h 15", "17h15", "17:15"]},
    {"id": "rai5", "cat": "raisonnement", "messages": u(
        "Marie est plus grande que Paul. Paul est plus grand que Lea. Lea est plus grande que Hugo. "
        "Qui est le deuxieme plus petit ? Termine par 'Reponse : <prenom>'."),
     "attendu": ["reponse : lea", "réponse : léa", "réponse : lea", "reponse: lea", "réponse: léa", "**léa**", "**lea**"]},
    {"id": "rai6", "cat": "raisonnement", "messages": u(
        "Un article coute 80 $. Il baisse de 25 %, puis augmente de 25 %. Quel est son prix final en dollars ? "
        "Termine par 'Reponse : <nombre>'."),
     "attendu": ["75"]},

    # ---------- Agent (appel d'outil attendu) ----------
    {"id": "ag1", "cat": "agent", "outils": True, "outil": "meteo", "args": {"ville": "montr"}, "messages": u(
        "Il fait quel temps a Montreal en ce moment ?")},
    {"id": "ag2", "cat": "agent", "outils": True, "outil": "lire_fichier", "args": {"chemin": "notes.txt"}, "messages": u(
        "Ouvre le fichier D:\\Docs\\notes.txt et dis-moi ce qu'il contient.")},
    {"id": "ag3", "cat": "agent", "outils": True, "outil": "executer_powershell", "args": {"commande": "get-"}, "messages": u(
        "Liste les 5 plus gros fichiers du dossier D:\\Videos.")},
    {"id": "ag4", "cat": "agent", "outils": True, "outil": "calculer", "args": {"expression": "1234"}, "messages": u(
        "Combien font 1234 * 5678 ? Utilise l'outil de calcul.")},
    {"id": "ag5", "cat": "agent", "outils": True, "outil": None, "messages": u(
        "Bonjour ! Comment vas-tu ?")},   # aucun outil ne doit etre appele
    {"id": "ag6", "cat": "agent", "outils": True, "outil": "envoyer_courriel", "args": {"destinataire": "paul@exemple.com"}, "messages": u(
        "Envoie un courriel a paul@exemple.com pour lui dire que la reunion de demain est reportee a jeudi 10 h.")},
]
