"""Compare le bloc d'experts original d'EMO et une version qui saute les experts sans jeton.
Poids aleatoires, petite taille : valide la logique, pas la vitesse ni la qualite d'EMO."""
import inspect, sys, tempfile, textwrap
from types import SimpleNamespace
import torch
import bloc_emo_original as orig
from accelerate import disk_offload
from accelerate.hooks import AlignDevicesHook

src = textwrap.dedent(inspect.getsource(orig.EmoSparseMoeBlock.forward))
avant = "    idx, top_x = torch.where(expert_mask[expert_idx])\n"
assert src.count(avant) == 1
ns = dict(vars(orig))
exec(src.replace(avant, avant + "        if top_x.numel() == 0:\n            continue\n"), ns)

class BlocSaut(orig.EmoSparseMoeBlock):
    forward = ns["forward"]

dev = torch.device(sys.argv[1] if len(sys.argv) > 1 else "cpu")
print("appareil :", torch.cuda.get_device_name(0) if dev.type == "cuda" else "processeur")

cfg = SimpleNamespace(hidden_size=64, intermediate_size=32, hidden_act="silu",
                      num_experts_per_tok=8, norm_topk_prob=False, dense_mlp_bias=False)

def construire(cls, dtype):
    torch.manual_seed(0)
    return cls(cfg, 128, 1).to(dev, dtype).eval()

def appels(bloc, x):
    vus = []
    hs = [e.register_forward_pre_hook(lambda m, a, i=i: vus.append(i)) for i, e in enumerate(bloc.experts)]
    with torch.no_grad(): y, r = bloc(x)
    for h in hs: h.remove()
    return y, r, vus

for dtype in (torch.float32, torch.bfloat16):
    a, b = construire(orig.EmoSparseMoeBlock, dtype), construire(BlocSaut, dtype)
    for n in (1, 8, 64):
        ident = True; na = nb = 0
        for g in range(50):
            torch.manual_seed(g); x = torch.randn(1, n, 64, dtype=dtype).to(dev)
            ya, ra, va = appels(a, x); yb, rb, vb = appels(b, x)
            ident &= torch.equal(ya, yb) and torch.equal(ra, rb); na += len(va); nb += len(vb)
        print(f"{str(dtype):15} jetons={n:3} identique_au_bit={ident} experts appeles : original {na/50:.1f}, saut {nb/50:.1f}")
        assert ident

# Accelerate : poids sur disque, un hook par sous-module. Combien de poids sont charges ?
compte = [0]; vrai = AlignDevicesHook.pre_forward
def espion(self, module, *ar, **kw):
    if self.offload: compte[0] += sum(p.numel() for p in module.parameters(recurse=False))
    return vrai(self, module, *ar, **kw)
AlignDevicesHook.pre_forward = espion
par_expert = 3 * 64 * 32
for nom, cls in (("original", orig.EmoSparseMoeBlock), ("saut", BlocSaut)):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        m = construire(cls, torch.float32); torch.manual_seed(1); x = torch.randn(1, 1, 64).to(dev)
        with torch.no_grad(): ref = m(x)[0]
        disk_offload(m, d, execution_device=dev); compte[0] = 0
        with torch.no_grad(): y = m(x)[0]
        print(f"Accelerate disque, 1 jeton, {nom:8}: experts charges = {(compte[0]-64*128)/par_expert:.1f}, sortie identique = {torch.equal(ref, y)}")
        del m
