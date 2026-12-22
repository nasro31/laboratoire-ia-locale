"""EMO corrige (saut) ou d'origine (ref) sur des textes varies ; note les experts utilises a chaque etape.
Arguments : saut|ref  nombre_de_jetons  [numeros de textes, ex. 1,3]"""
import ctypes, json, os, shutil, sys, threading, time
from pathlib import Path
import psutil, torch
from transformers import AutoTokenizer
from emo_src import modeling_emo as emo
from saut_experts import appliquer

TEXTES = {
 "geo_court": "The three largest cities in Canada are",
 "biologie": "Photosynthesis is the process by which green plants convert light energy into chemical energy. It takes place in the chloroplasts, where chlorophyll absorbs light, mostly in the blue and red wavelengths. Water molecules are split, oxygen is released, and the energy is stored in ATP and NADPH. In the second stage, known as the Calvin cycle,",
 "code": "def is_prime(n):\n    \"\"\"Return True if n is a prime number.\"\"\"\n    if n < 2:\n        return False\n    for i in range(2, int(n ** 0.5) + 1):\n        if n % i == 0:\n            return False\n    return True\n\n\ndef first_primes(count):\n    \"\"\"Return a list of the first `count` prime numbers.\"\"\"\n",
 "francais": "Le Saint-Laurent est un grand fleuve d'Amérique du Nord. Il relie les Grands Lacs à l'océan Atlantique et traverse plusieurs villes du Québec, dont",
 "maths": "Question: A baker makes 24 muffins every morning. She sells 15 of them before noon and gives 3 to her neighbours. How many muffins are left at the end of the day?\nAnswer: She starts with 24 muffins.",
 "histoire_long": "The Industrial Revolution began in Britain in the second half of the eighteenth century and gradually spread to the rest of Europe and to North America. Before this period most people lived in the countryside, and goods were made by hand at home or in small workshops. Several changes came together to transform this way of life. Improvements in agriculture allowed fewer farmers to feed more people, which freed workers to move to the towns. Large deposits of coal and iron were available close to rivers and ports, so that raw materials could be moved cheaply. Merchants who had grown rich from overseas trade were looking for new places to invest their money. The textile industry was the first to be transformed. Machines such as the spinning jenny and the water frame made it possible to produce thread far more quickly than before, and the power loom later did the same for weaving. These machines were too large and expensive for a family home, so they were installed in factories, first next to fast rivers and later wherever coal could be delivered. The steam engine, greatly improved by James Watt, provided a reliable source of power that did not depend on the weather or the season. Railways followed in the nineteenth century, carrying passengers and freight at speeds that had never been seen before. The social consequences were profound. Cities grew faster than houses could be built, and",
}
MODE, N = sys.argv[1], int(sys.argv[2]); assert MODE in ("ref", "saut")
noms = list(TEXTES) if len(sys.argv) < 4 else [list(TEXTES)[int(i)] for i in sys.argv[3].split(",")]
MODELE, G = r"D:\Projet_EMO\modele_bf16", 2**30
SORTIE = Path(r"D:\Projet_EMO\resultats"); debut = time.time()

class MS(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(c, ctypes.c_ulonglong) for c in
                ("tp", "ap", "tc", "ac", "tv", "av", "ae")]
def memoire():
    m = MS(); m.l = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ap / G, m.ac / G
def lu(): return psutil.disk_io_counters(perdisk=True)["PhysicalDrive0"].read_bytes / G
mini = [1e9, 1e9]
def garde():
    while True:
        a, c = memoire(); mini[0] = min(mini[0], a); mini[1] = min(mini[1], c); d = shutil.disk_usage("D:\\").free / G
        if a < 1.2 or c < 1.5 or d < 15 or time.time() - debut > 500:
            print(f"ARRET DE SECURITE : RAM {a:.1f}, reservable {c:.1f}, D: {d:.1f} Gio, {time.time()-debut:.0f} s", flush=True); os._exit(3)
        time.sleep(0.25)
threading.Thread(target=garde, daemon=True).start()

if MODE == "saut": appliquer(emo)   # AVANT de creer le modele
tok = AutoTokenizer.from_pretrained(MODELE)
m = emo.EmoForCausalLM.from_pretrained(MODELE, dtype=torch.bfloat16, device_map="auto",
      max_memory={0: "8.0GiB", "cpu": "3.0GiB"}, offload_folder=r"D:\Projet_EMO\offload").eval()
vus = []
for c, couche in enumerate(m.model.layers):
    for i, e in enumerate(couche.mlp.experts):
        e.register_forward_pre_hook(lambda mod, a, c=c, i=i: vus.append(c * 128 + i) if a[0].numel() else None)

res = {}
for nom in noms:
    x = tok(TEXTES[nom], return_tensors="pt").input_ids.to(0); cache, pas, jetons, logits = None, [], [], []
    with torch.no_grad():
        for _ in range(N):
            vus.clear(); l0 = lu(); t = time.time()
            o = m(x, past_key_values=cache, use_cache=True, output_router_logits=False)
            g = o.logits[0, -1].float().cpu(); cache = o.past_key_values
            pas.append(dict(lus=x.shape[1], s=time.time() - t, ssd=lu() - l0, experts=list(vus)))
            jetons.append(int(g.argmax())); logits.append(g); x = torch.tensor([[jetons[-1]]], device=0)
            if jetons[-1] == tok.eos_token_id: break
    s = sorted(p["s"] for p in pas[1:]) or [0]
    res[nom] = dict(pas=pas, texte=tok.decode(jetons), jetons=jetons)
    torch.save(torch.stack(logits), SORTIE / f"varie_{MODE}_{nom}.pt")
    print(f"{nom}: {pas[0]['lus']} jetons lus en {pas[0]['s']:.1f} s ({len(pas[0]['experts'])} experts, SSD {pas[0]['ssd']:.1f} Gio) ; "
          f"par jeton median {s[len(s)//2]:.2f} s, max {s[-1]:.2f} s, SSD {sum(p['ssd'] for p in pas[1:])/max(len(pas)-1,1):.2f} Gio\n   -> {res[nom]['texte']!r}", flush=True)
(SORTIE / f"varie_{MODE}.json").write_text(json.dumps(res), encoding="utf-8")
print(f"carte pic {torch.cuda.max_memory_allocated()/G:.1f}, RAM libre min {mini[0]:.1f}, reservable min {mini[1]:.1f} Gio, total {time.time()-debut:.0f} s")
