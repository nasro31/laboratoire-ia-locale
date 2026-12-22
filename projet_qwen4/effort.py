# -*- coding: utf-8 -*-
"""Compare la longueur de reflexion high / xhigh sur un probleme difficile (meme serveur, par requete)."""
import json, sys, urllib.request

PROBLEME = ("Combien d'entiers entre 1 et 1000 (inclus) sont divisibles par 3 ou par 5, mais PAS par 7 ? "
            "Termine par 'Reponse : <nombre>'.")  # attendu : 401

def demander(effort, port):
    corps = {"messages": [{"role": "user", "content": PROBLEME}], "max_tokens": 30000,
             "temperature": 0.6, "chat_template_kwargs": {"reasoning_effort": effort}}
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=json.dumps(corps).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        rep = json.load(r)
    m = rep["choices"][0]["message"]
    raison = m.get("reasoning_content") or ""
    return {"effort": effort, "jetons_total": rep["usage"]["completion_tokens"],
            "caracteres_reflexion": len(raison), "secondes": round(rep["timings"]["predicted_ms"] / 1000, 1),
            "vitesse": round(rep["timings"]["predicted_per_second"], 1),
            "fin": (m.get("content") or "")[-300:]}

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8091
    for effort in ("high", "xhigh", "high", "xhigh"):
        r = demander(effort, port)
        print(json.dumps(r, ensure_ascii=False), flush=True)
