"""Vrai EMO bf16 sur carte + RAM + SSD. Argument : ref (code d'origine) ou saut (experts inutiles sautes)."""
import ctypes, json, os, shutil, sys, threading, time
from pathlib import Path
import psutil, torch
from transformers import AutoTokenizer
from emo_src import modeling_emo as emo
from saut_experts import appliquer

MODE = sys.argv[1]; assert MODE in ("ref", "saut")
N = int(sys.argv[2]) if len(sys.argv) > 2 else 8
MODELE, G = r"D:\Projet_EMO\modele_bf16", 2**30
SORTIE = Path(r"D:\Projet_EMO\resultats"); SORTIE.mkdir(exist_ok=True)

class MS(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(c, ctypes.c_ulonglong) for c in
                ("tp", "ap", "tc", "ac", "tv", "av", "ae")]
def memoire():  # RAM libre, memoire encore reservable
    m = MS(); m.l = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ap / G, m.ac / G
def lu(): return psutil.disk_io_counters(perdisk=True)["PhysicalDrive0"].read_bytes / G  # Samsung = D:

mini = [1e9, 1e9]; rss = [0]; debut = time.time()
def garde():
    p = psutil.Process()
    while True:
        a, c = memoire(); mini[0] = min(mini[0], a); mini[1] = min(mini[1], c); rss[0] = max(rss[0], p.memory_info().rss / G)
        d = shutil.disk_usage("D:\\").free / G
        if a < 1.2 or c < 1.5 or d < 15 or time.time() - debut > 280:
            print(f"ARRET DE SECURITE : RAM {a:.1f}, reservable {c:.1f}, D: {d:.1f} Gio, {time.time()-debut:.0f} s", flush=True); os._exit(3)
        time.sleep(0.25)
threading.Thread(target=garde, daemon=True).start()

ram, res = memoire(); vram = torch.cuda.mem_get_info()[0] / G
budget = {0: "8.0GiB", "cpu": "3.0GiB"}  # fixe : memes places pour toutes les versions
print(f"[{MODE}] libre : RAM {ram:.1f}, reservable {res:.1f}, carte {vram:.1f} Gio ; budget {budget}", flush=True)

if MODE == "saut": appliquer(emo)   # AVANT de creer le modele
tok = AutoTokenizer.from_pretrained(MODELE)
t = time.time(); l0 = lu()
m = emo.EmoForCausalLM.from_pretrained(MODELE, dtype=torch.bfloat16, device_map="auto", max_memory=budget,
                                       offload_folder=r"D:\Projet_EMO\offload").eval()
ou = {}
for k, v in m.hf_device_map.items(): ou.setdefault(str(v), []).append(k.replace("model.", ""))
print(f"charge en {time.time()-t:.1f} s, SSD lu {lu()-l0:.1f} Gio ; places {ou}", flush=True)

n = [0]
for c in m.model.layers:
    for e in c.mlp.experts: e.register_forward_pre_hook(lambda *a: n.__setitem__(0, n[0] + 1))

x = tok("The capital of France is", return_tensors="pt").input_ids.to(0)
etapes, logits, jetons, cache = [], [], [], None
with torch.no_grad():
    for i in range(N):
        n[0] = 0; l0 = lu(); t = time.time()
        o = m(x, past_key_values=cache, use_cache=True, output_router_logits=False)
        g = o.logits[0, -1].float().cpu(); cache = o.past_key_values
        etapes.append(dict(jetons_lus=x.shape[1], s=time.time() - t, appels=n[0], ssd=lu() - l0))
        logits.append(g); jetons.append(int(g.argmax())); x = torch.tensor([[jetons[-1]]], device=0)
        e = etapes[-1]; print(f"  {i+1}: {e['s']:.2f} s, appels {e['appels']}, SSD {e['ssd']:.2f} Gio, {tok.decode(jetons[-1])!r}", flush=True)
s = sorted(e["s"] for e in etapes[1:])
r = dict(mode=MODE, texte=tok.decode(jetons), invite_s=etapes[0]["s"], median_jeton_s=s[len(s)//2], etapes=etapes, places=ou,
         vram_pic=torch.cuda.max_memory_allocated() / G, rss_pic=rss[0], ram_libre_min=mini[0], reservable_min=mini[1])
(SORTIE / f"essai_{MODE}.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
torch.save(dict(jetons=jetons, logits=torch.stack(logits)), SORTIE / f"essai_{MODE}.pt")
print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items() if k not in ("etapes", "places")}, flush=True)
