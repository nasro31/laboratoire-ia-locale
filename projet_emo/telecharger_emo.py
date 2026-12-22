"""Télécharge EMO (révision figée) sur D:, s'arrête sous 15 Gio libres, puis vérifie tout.

Relancer le script reprend le téléchargement là où il s'est arrêté.
"""
import ctypes
import hashlib
import os
import shutil
import sys
import threading
import time
from pathlib import Path

RACINE = Path(r"D:\Projet_EMO")
CIBLE = RACINE / "modele"
DEPOT = "allenai/Emo_1b14b_1T"
REVISION = "007852b1e3d22222f8ee03c6a53fa30e47898dcb"
SEUIL = 15 * 2**30

# Caches sur D:, pas sur C:
os.environ["HF_HOME"] = str(RACINE / ".hf_cache")
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"

from huggingface_hub import HfApi, snapshot_download  # noqa: E402


def libre():
    return shutil.disk_usage("D:\\").free


def surveiller():
    dernier = 0
    while True:
        l = libre()
        if l < SEUIL:
            print(f"ARRET : D: sous 15 Gio ({l / 2**30:.1f})", flush=True)
            os._exit(3)
        if time.time() - dernier > 60:
            print(f"{time.strftime('%H:%M:%S')} libre D: {l / 2**30:.1f} Gio", flush=True)
            dernier = time.time()
        time.sleep(2)


infos = HfApi().model_info(DEPOT, revision=REVISION, files_metadata=True, token=False)
assert infos.sha == REVISION
total = sum(f.size for f in infos.siblings)
deja = sum(p.stat().st_size for p in CIBLE.rglob("*") if p.is_file()) if CIBLE.exists() else 0
print(f"{len(infos.siblings)} fichiers, {total / 2**30:.2f} Gio, deja {deja / 2**30:.2f}", flush=True)
if libre() - max(total - deja, 0) < SEUIL:
    sys.exit("ARRET : pas assez de place")

# Empêche la mise en veille automatique pendant ce script seulement
ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
threading.Thread(target=surveiller, daemon=True).start()

snapshot_download(DEPOT, revision=REVISION, local_dir=CIBLE, token=False, max_workers=4)
print("Telechargement fini, verification...", flush=True)

erreurs = 0
for f in infos.siblings:
    p = CIBLE / f.rfilename
    if not p.is_file() or p.stat().st_size != f.size:
        ok = False
    elif f.lfs:
        with open(p, "rb") as h:
            ok = hashlib.file_digest(h, "sha256").hexdigest() == f.lfs.sha256
    else:  # petits fichiers : empreinte git
        d = p.read_bytes()
        ok = hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest() == f.blob_id
    erreurs += not ok
    print("OK  " if ok else "FAUX", f.rfilename, f.size, flush=True)
print(f"RESULTAT : {len(infos.siblings) - erreurs}/{len(infos.siblings)} fichiers conformes, "
      f"libre D: {libre() / 2**30:.1f} Gio", flush=True)
sys.exit(1 if erreurs else 0)
