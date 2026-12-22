"""Copie EMO de float32 vers bfloat16, fichier par fichier, et vérifie chaque tenseur relu.

L'original (modele/) n'est jamais modifié. Un fichier déjà converti est seulement revérifié.
"""
import json, os, shutil, sys
from pathlib import Path
import torch
from safetensors import safe_open
from safetensors.torch import save_file

SRC, DST = Path(r"D:\Projet_EMO\modele"), Path(r"D:\Projet_EMO\modele_bf16")
SEUIL = 15 * 2**30
DST.mkdir(exist_ok=True)
index = json.loads((SRC / "model.safetensors.index.json").read_text(encoding="utf-8"))
vus, octets, pire = {}, 0, 0.0

for src in sorted(SRC.glob("*.safetensors")):
    dst = DST / src.name
    if not dst.exists():
        if shutil.disk_usage("D:\\").free - src.stat().st_size // 2 < SEUIL:
            sys.exit("ARRET : D: passerait sous 15 Gio")
        with safe_open(src, "pt") as f:
            t = {k: f.get_tensor(k).to(torch.bfloat16) for k in f.keys()}
        tmp = dst.with_suffix(".tmp")
        save_file(t, tmp, metadata={"format": "pt"})
        del t
        os.replace(tmp, dst)
    with safe_open(src, "pt") as a, safe_open(dst, "pt") as b:
        assert set(a.keys()) == set(b.keys()), src.name
        for k in a.keys():
            x, y = a.get_tensor(k), b.get_tensor(k)
            assert y.dtype == torch.bfloat16 and torch.equal(x.to(torch.bfloat16), y), k
            assert torch.isfinite(x).all() and torch.isfinite(y).all(), k
            pire = max(pire, ((y.float() - x).norm() / x.norm().clamp_min(1e-30)).item())
            vus[k] = src.name
            octets += y.numel() * 2
    print("OK", src.name, flush=True)

assert vus == index["weight_map"]
for p in SRC.iterdir():
    if p.is_file() and p.suffix != ".safetensors":
        shutil.copy2(p, DST / p.name)
cfg = json.loads((SRC / "config.json").read_text(encoding="utf-8"))
cfg["dtype"] = "bfloat16"
(DST / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
index["metadata"]["total_size"] = octets
(DST / "model.safetensors.index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
print(f"RESULTAT : {len(vus)} tenseurs verifies, {octets/2**30:.2f} Gio, "
      f"ecart relatif max {pire:.5f}, libre D: {shutil.disk_usage('D:').free/2**30:.1f} Gio")
