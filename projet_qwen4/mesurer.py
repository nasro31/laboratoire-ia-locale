# -*- coding: utf-8 -*-
"""Lance les 24 taches contre un llama-server deja demarre et enregistre reponses + vitesses.

Usage : python mesurer.py <etiquette> [--port 8091]
Ecrit resultats/<etiquette>.json. Note automatique pour code / raisonnement / agent.
"""
import argparse, json, re, sys, time, unicodedata, urllib.request, subprocess, tempfile, os

sys.path.insert(0, os.path.dirname(__file__))
from taches import TACHES, OUTILS

def sans_accents(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()

def appeler(port, messages, outils, max_tokens):
    corps = {"messages": messages, "max_tokens": max_tokens, "temperature": 0.6, "top_p": 0.95}
    if outils:
        corps["tools"] = OUTILS
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                                 data=json.dumps(corps).encode(), headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=900) as r:
        rep = json.load(r)
    return rep, time.time() - t0

def extraire_code(texte):
    m = re.findall(r"```(?:python)?\s*\n(.*?)```", texte, re.S)
    return m[-1] if m else texte

def tester_code(code, tests):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(code + "\n\n" + tests + "\nprint('OK')\n")
        chemin = f.name
    try:
        r = subprocess.run([sys.executable, "-I", chemin], capture_output=True, text=True, timeout=20)
        return r.stdout.strip().endswith("OK"), (r.stderr or "")[-300:]
    except subprocess.TimeoutExpired:
        return False, "timeout"
    finally:
        os.unlink(chemin)

def noter(t, msg):
    texte = msg.get("content") or ""
    appels = msg.get("tool_calls") or []
    if t["cat"] == "code":
        ok, err = tester_code(extraire_code(texte), t["code"])
        return ok, err
    if "attendu" in t:
        n = sans_accents(texte).replace("*", "")
        return any(sans_accents(a).replace("*", "") in n for a in t["attendu"]), ""
    if t["cat"] == "agent":
        if t["outil"] is None:
            return len(appels) == 0, f"{len(appels)} appel(s)"
        if not appels:
            return False, "aucun appel"
        f = appels[0]["function"]
        try:
            args = json.loads(f.get("arguments") or "{}")
        except json.JSONDecodeError:
            return False, "arguments illisibles"
        ok = f["name"] == t["outil"] and all(
            sans_accents(v) in sans_accents(str(args.get(k, ""))) for k, v in t.get("args", {}).items())
        return ok, f"{f['name']} {json.dumps(args, ensure_ascii=False)[:120]}"
    return None, "note manuelle"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("etiquette")
    ap.add_argument("--port", type=int, default=8091)
    ap.add_argument("--max-tokens", type=int, default=6000)
    ap.add_argument("--ids", default="", help="liste d'ids separes par des virgules")
    ap.add_argument("--repetitions", type=int, default=1)
    a = ap.parse_args()
    res = []
    choix = [t for t in TACHES if not a.ids or t["id"] in a.ids.split(",")]
    for t in [t for t in choix for _ in range(a.repetitions)]:
        try:
            rep, duree = appeler(a.port, t["messages"], t.get("outils"), a.max_tokens)
        except Exception as e:
            res.append({"id": t["id"], "cat": t["cat"], "erreur": str(e)})
            print(t["id"], "ERREUR", e, flush=True)
            continue
        msg = rep["choices"][0]["message"]
        tim = rep.get("timings", {})
        ok, detail = noter(t, msg)
        res.append({"id": t["id"], "cat": t["cat"], "ok": ok, "detail": detail, "duree_s": round(duree, 1),
                    "jetons_sortie": rep.get("usage", {}).get("completion_tokens"),
                    "vitesse_gen": round(tim.get("predicted_per_second", 0), 1),
                    "vitesse_lecture": round(tim.get("prompt_per_second", 0), 1),
                    "brouillon_acceptes": tim.get("draft_n_accepted"), "brouillon_proposes": tim.get("draft_n"),
                    "reponse": msg.get("content"), "raisonnement": (msg.get("reasoning_content") or "")[:4000],
                    "appels": msg.get("tool_calls")})
        r = res[-1]
        print(f"{t['id']:6} {str(ok):5} {r['vitesse_gen']:6} t/s {r['jetons_sortie']} jetons {r['duree_s']} s  {detail[:60]}", flush=True)
    os.makedirs(os.path.join(os.path.dirname(__file__), "resultats"), exist_ok=True)
    sortie = os.path.join(os.path.dirname(__file__), "resultats", f"{a.etiquette}.json")
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    notes = [r for r in res if r.get("ok") is not None]
    vit = [r["vitesse_gen"] for r in res if r.get("vitesse_gen")]
    print(f"\n{a.etiquette} : {sum(1 for r in notes if r['ok'])}/{len(notes)} reussis (auto) ; "
          f"vitesse mediane {sorted(vit)[len(vit)//2] if vit else 0} t/s ; fichier {sortie}")

if __name__ == "__main__":
    main()
