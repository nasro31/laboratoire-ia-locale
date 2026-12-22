"""Vitesse et exactitude du chargeur. Argument : taille du cache sur la carte, en Gio."""
import ast, json, sys, time
from pathlib import Path
import psutil, torch
from transformers import AutoTokenizer
from chargeur_experts import charger
GIO = float(sys.argv[1]); G = 2**30; S = Path(r"D:\Projet_EMO\resultats"); MODELE = r"D:\Projet_EMO\modele_bf16"
libre = torch.cuda.mem_get_info()[0] / G
if GIO + 2.2 > libre: sys.exit(f"ARRET : cache {GIO} Gio trop grand, {libre:.1f} Gio libres sur la carte")
if psutil.virtual_memory().available / G < 4: sys.exit("ARRET : moins de 4 Gio de RAM libre")
arbre = ast.parse(Path("essai_varie.py").read_text(encoding="utf-8"))
TEXTES = next(ast.literal_eval(n.value) for n in arbre.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "TEXTES")
ref = json.loads((S / "varie_saut.json").read_text(encoding="utf-8"))
def lu(): return psutil.disk_io_counters(perdisk=True)["PhysicalDrive0"].read_bytes / G
t = time.time(); m, c = charger(MODELE, GIO); tok = AutoTokenizer.from_pretrained(MODELE); torch.cuda.synchronize()
print(f"== cache {GIO} Gio ({c.places} experts), pret en {time.time()-t:.1f} s, attention {m.config._attn_implementation}", flush=True)
tous, tout_ok, res = [], True, {}
for nom, texte in TEXTES.items():
    attendu = torch.load(S / f"varie_saut_{nom}.pt"); x = tok(texte, return_tensors="pt").input_ids.cuda()
    kv, temps, L, J = None, [], [], []; l0 = lu(); h0 = q0 = 0
    with torch.no_grad():
        for i in range(len(attendu)):
            t = time.perf_counter()
            o = m(x, past_key_values=kv, use_cache=True, output_router_logits=False); g = o.logits[0, -1].float().cpu()
            temps.append(time.perf_counter() - t); kv = o.past_key_values
            if i == 0: h0, q0 = c.trouves, c.charges
            L.append(g); J.append(int(g.argmax())); x = torch.tensor([[J[-1]]], device="cuda")
    L = torch.stack(L); ok = torch.equal(L, attendu) and J == ref[nom]["jetons"]; tout_ok &= ok
    h, q = c.trouves - h0, c.charges - q0; s = sorted(temps[1:]); tous += temps[1:]
    res[nom] = dict(invite_s=temps[0], mediane_s=s[len(s)//2], max_s=s[-1], trouves=h/(h+q), identique=ok)
    print(f"  {nom}: lecture {temps[0]:.2f} s, jeton median {s[len(s)//2]:.3f} s, max {s[-1]:.3f} s, cache {100*h/(h+q):.0f} %, SSD {lu()-l0:.2f} Gio, identique {ok}"
          + ("" if ok else f" (ecart max {(L-attendu).abs().max().item():.4f}, memes jetons {J == ref[nom]['jetons']})"), flush=True)
tous.sort(); r = dict(cache_gio=GIO, mediane_s=tous[len(tous)//2], moyenne_s=sum(tous)/len(tous), vram_pic=torch.cuda.max_memory_allocated()/G, identique=tout_ok, textes=res)
(S / f"chargeur_{GIO:g}.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
print(f"  TOTAL : median {r['mediane_s']:.3f} s, moyenne {r['moyenne_s']:.3f} s/jeton, carte pic {r['vram_pic']:.1f} Gio, tout identique {tout_ok}")
