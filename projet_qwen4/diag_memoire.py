# -*- coding: utf-8 -*-
"""Diagnostic memoire de llama-server : prive, partie fichier du modele, fichier d'echange.

Usage : python diag_memoire.py <etiquette>
"""
import sys
import psutil

GO = 2 ** 30


def mesurer(etiquette):
    p = next(x for x in psutil.process_iter(["name"]) if (x.info["name"] or "").lower() == "llama-server.exe")
    mi = p.memory_info()          # Windows : rss = ensemble de travail, private = octets prives (commit)
    fichier_modele = 0.0
    try:
        for m in p.memory_maps(grouped=True):
            if m.path.lower().endswith(".gguf"):
                fichier_modele += m.rss
    except psutil.AccessDenied:
        fichier_modele = float("nan")
    vm, sw = psutil.virtual_memory(), psutil.swap_memory()
    ligne = (f"{etiquette:<22} prive {mi.private / GO:5.1f} Go | ensemble de travail {mi.rss / GO:5.1f} Go | "
             f"dont fichier modele {fichier_modele / GO:5.1f} Go | RAM dispo {vm.available / GO:4.1f} Go | "
             f"fichier d'echange utilise {sw.used / GO:4.1f} / {sw.total / GO:4.1f} Go")
    print(ligne, flush=True)
    with open(r"D:\Projet_Qwen4\resultats\diag_memoire.log", "a", encoding="utf-8") as f:
        f.write(ligne + "\n")


if __name__ == "__main__":
    mesurer(sys.argv[1] if len(sys.argv) > 1 else "mesure")
