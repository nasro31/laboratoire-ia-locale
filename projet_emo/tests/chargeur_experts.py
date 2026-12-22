"""EMO avec experts charges a la demande : fichiers gardes ouverts + cache LRU sur la carte.

charger(modele, cache_gio) -> (modele pret, cache). Ne modifie aucun fichier d'EMO.
Tout le reste du modele (attention, routeurs, vocabulaire : ~1,3 Gio) reste sur la carte.
"""
import inspect, json, textwrap
from collections import OrderedDict
from pathlib import Path
import torch, torch.nn.functional as F
from accelerate import init_empty_weights
from safetensors import safe_open
from emo_src import modeling_emo as emo
from emo_src.configuration_emo import EmoConfig

BOUCLE = "for expert_idx in range(self.num_experts):"


def _forward_rapide():
    """Forward d'origine, mais la boucle ne parcourt que les experts choisis (meme ordre croissant)."""
    src = textwrap.dedent(inspect.getsource(emo.EmoSparseMoeBlock.forward))
    if src.count(BOUCLE) != 1:
        raise RuntimeError("Le code d'EMO a change : correction non appliquee.")
    ns = dict(vars(emo))
    exec(src.replace(BOUCLE, "for expert_idx in selected_experts.unique().tolist():"), ns)
    return ns["forward"]


class CacheExperts:
    def __init__(self, dossier, cfg, cache_gio, device):
        self.dossier, self.device = Path(dossier), device
        self.poids = json.loads((self.dossier / "model.safetensors.index.json").read_text(encoding="utf-8"))["weight_map"]
        self.fichiers = {f: safe_open(self.dossier / f, "pt") for f in set(self.poids.values())}
        h, i = cfg.hidden_size, cfg.intermediate_size
        self.places = int(cache_gio * 2**30 // (3 * h * i * 2))
        if self.places < 1:
            raise ValueError("cache trop petit")
        self.bloc = torch.empty((self.places, 3, h * i), dtype=torch.bfloat16, device=device)
        self.vues = [(b[0].view(i, h), b[1].view(i, h), b[2].view(h, i)) for b in self.bloc]
        self.lru, self.libres = OrderedDict(), list(range(self.places))
        self.trouves = self.charges = 0

    def lire(self, nom):
        t = self.fichiers[self.poids[nom]].get_tensor(nom)
        assert t.dtype == torch.bfloat16, nom
        return t

    def obtenir(self, cle):
        place = self.lru.get(cle)
        if place is not None:
            self.lru.move_to_end(cle); self.trouves += 1
            return self.vues[place]
        # Expert le moins recemment utilise remplace ; retire du cache AVANT d'ecraser sa place.
        place = self.libres.pop() if self.libres else self.lru.popitem(last=False)[1]
        try:
            for vue, p in zip(self.vues[place], ("gate", "up", "down")):
                vue.copy_(self.lire(f"model.layers.{cle[0]}.mlp.experts.{cle[1]}.{p}_proj.weight"))
        except BaseException:
            self.libres.append(place); raise
        self.lru[cle] = place; self.charges += 1
        return self.vues[place]


class ExpertPagine(torch.nn.Module):
    def __init__(self, cache, couche, numero, act):
        super().__init__()
        self.cache, self.cle, self.act_fn = cache, (couche, numero), act

    def forward(self, x):
        g, u, d = self.cache.obtenir(self.cle)
        return F.linear(self.act_fn(F.linear(x, g)) * F.linear(x, u), d)


def charger(dossier, cache_gio, device="cuda"):
    cfg = EmoConfig.from_pretrained(dossier)
    with init_empty_weights(include_buffers=False):
        m = emo.EmoForCausalLM(cfg)
    cache = CacheExperts(dossier, cfg, cache_gio, device)
    rapide = _forward_rapide()
    for c, couche in enumerate(m.model.layers):
        couche.mlp.forward = rapide.__get__(couche.mlp)
        couche.mlp.experts = torch.nn.ModuleList(
            ExpertPagine(cache, c, i, e.act_fn) for i, e in enumerate(couche.mlp.experts))
    base = {k: cache.lire(k).to(device) for k in cache.poids if ".mlp.experts." not in k}
    r = m.load_state_dict(base, strict=True, assign=True)
    assert not r.missing_keys and not any(p.is_meta for p in m.parameters())
    return m.eval().requires_grad_(False), cache
