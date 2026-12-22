import json, time, torch
from collections import OrderedDict
from safetensors import safe_open
R=r"D:\Projet_EMO\resultats"; D=r"D:\Projet_EMO\modele_bf16"
for n in ("code","histoire_long"):
    a,b=(torch.load(f"{R}\\varie_{m}_{n}.pt") for m in ("ref","saut")); k=len(a)
    print(n,"logits identiques:",torch.equal(a,b[:k]),"ecart max",(a-b[:k]).abs().max().item())
v=json.load(open(R+r"\varie_saut.json",encoding="utf-8"))
MO=12.6e6/2**30
print("\nCache LRU simule, tous textes a la suite (13 couches hors carte) : % trouves en cache pendant la generation")
for gio in (1,2,3,4,6,8):
    cap=int(gio/MO); c=OrderedDict(); h=t=0
    for r in v.values():
        for i,p in enumerate(r["pas"]):
            for e in p["experts"]:
                if e<3*128: continue
                ok=e in c
                if i: t+=1; h+=ok
                if ok: c.move_to_end(e)
                else:
                    c[e]=1
                    if len(c)>cap: c.popitem(last=False)
    print(f"  {gio} Gio ({cap} experts): {100*h/t:.0f} %")
for n,r in v.items():
    s=set(e for p in r["pas"][1:] for e in p["experts"]); print(f"  {n}: {len(s)} experts differents sur 2048 en generation")
# Cout d'un chargement : rouvrir le fichier a chaque tenseur (Accelerate) contre fichiers gardes ouverts
wm=json.load(open(D+r"\model.safetensors.index.json"))["weight_map"]
noms=[f"model.layers.{e//128}.mlp.experts.{e%128}.{p}_proj.weight" for e in v["code"]["pas"][5]["experts"] if e>=384 for p in("gate","up","down")]
def rouvrir():
    for k in noms:
        with safe_open(f"{D}\\{wm[k]}","pt") as f: f.get_tensor(k).to("cuda")
    torch.cuda.synchronize()
fs={w:safe_open(f"{D}\\{w}","pt") for w in set(wm.values())}
def ouverts():
    for k in noms: fs[wm[k]].get_tensor(k).to("cuda")
    torch.cuda.synchronize()
ram=[fs[wm[k]].get_tensor(k).clone() for k in noms]
def depuis_ram():
    for x in ram: x.to("cuda")
    torch.cuda.synchronize()
rouvrir(); ouverts()
print(f"\n{len(noms)} tenseurs d'un jeton :")
for f in (rouvrir,ouverts,depuis_ram):
    d=[]
    for _ in range(5): t0=time.perf_counter(); f(); d.append(time.perf_counter()-t0)
    print(f"  {f.__name__}: {sorted(d)[2]:.3f} s")
