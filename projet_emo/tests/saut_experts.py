"""Correction : ne pas appeler les experts qui n'ont aucun jeton. Ne modifie pas les fichiers d'EMO.
A appliquer AVANT de creer le modele : ensuite, transformers ou Accelerate peuvent figer l'ancien forward."""
import inspect, textwrap

def appliquer(module_emo):
    cls = module_emo.EmoSparseMoeBlock
    src = textwrap.dedent(inspect.getsource(cls.forward))
    ligne = "    idx, top_x = torch.where(expert_mask[expert_idx])\n"
    if src.count(ligne) != 1:
        raise RuntimeError("Le code d'EMO a change : correction non appliquee.")
    ns = dict(vars(module_emo))
    exec(src.replace(ligne, ligne + "        if top_x.numel() == 0:\n            continue\n"), ns)
    original = cls.forward
    cls.forward = ns["forward"]
    return original
