# -*- coding: utf-8 -*-
"""Envoie une lecture de N jetons (texte des consignes du harnais repete) puis une petite question.
Usage : python lecture_longue.py <nb_jetons> [nb_messages]
Chaque message ajoute ~2 000 jetons a la meme conversation (pour voir si la memoire monte a chaque message)."""
import json
import subprocess
import sys
import urllib.request

URL = "http://127.0.0.1:8091"
CONSIGNES = r"C:\Users\Phoenix\AppData\Local\Temp\claude\s\604730007630\scratchpad\consignes.json"


def post(chemin, corps):
    r = urllib.request.Request(URL + chemin, data=json.dumps(corps).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=1800))


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30000
    nb_messages = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    c = json.load(open(CONSIGNES, encoding="utf-8"))
    jetons = post("/tokenize", {"content": c["tools"] + c["injections"]})["tokens"]
    reserve = (jetons * 8)
    bloc = post("/detokenize", {"tokens": reserve[:n]})["content"]
    messages = [{"role": "system", "content": "Ancien journal :\n" + bloc}]
    pos = n
    for i in range(nb_messages):
        if i:
            ajout = post("/detokenize", {"tokens": reserve[pos:pos + 2000]})["content"]
            pos += 2000
            messages.append({"role": "user", "content": "Suite du journal :\n" + ajout})
            messages.append({"role": "assistant", "content": "Bien recu."})
        messages.append({"role": "user", "content": "Resume en une phrase."})
        rep = post("/v1/chat/completions", {"messages": messages, "max_tokens": 300,
                                             "chat_template_kwargs": {"reasoning_effort": "low"}})
        messages.pop()
        t = rep["timings"]
        print(f"message {i + 1} : contexte {rep['usage']['prompt_tokens']} jetons, lus {t['prompt_n']} "
              f"({t['prompt_ms'] / 1000:.0f} s), ecriture {t['predicted_per_second']:.1f} j/s", flush=True)
        subprocess.run([sys.executable, r"D:\Projet_Qwen4\diag_memoire.py", f"apres message {i + 1}"])


if __name__ == "__main__":
    main()
