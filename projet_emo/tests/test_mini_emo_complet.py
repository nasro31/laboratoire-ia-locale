"""Mini EMO complet, poids aleatoires : original contre correction (logits, routage, generation)."""
import sys, torch
from emo_src import modeling_emo as emo
from emo_src.configuration_emo import EmoConfig
from saut_experts import appliquer
dev = torch.device(sys.argv[1]); original = emo.EmoSparseMoeBlock.forward
cfg = EmoConfig(vocab_size=1000, hidden_size=128, intermediate_size=64, num_hidden_layers=4, num_attention_heads=4,
                num_key_value_heads=4, num_experts=128, num_experts_per_tok=8, num_shared_experts=1,
                pad_token_id=0, eos_token_id=None, output_router_logits=True)
ids = [torch.randint(1, 1000, (1, k), generator=torch.Generator().manual_seed(k)).to(dev) for k in (1, 7, 40)]

def passe(dtype):
    # Modele neuf a chaque fois : apres un premier passage, transformers fige l'ancien forward sur chaque bloc.
    torch.manual_seed(0); m = emo.EmoForCausalLM(cfg).to(dev, dtype).eval(); n = [0]; r = []
    for c in m.model.layers:
        for e in c.mlp.experts: e.register_forward_pre_hook(lambda *a: n.__setitem__(0, n[0] + 1))
    with torch.no_grad():
        for x in ids:
            o = m(x); r += [o.logits, *o.router_logits]
            r.append(m.generate(x, attention_mask=torch.ones_like(x), max_new_tokens=20, do_sample=False))
    return r, n[0], "forward" in vars(m.model.layers[0].mlp)

for dtype in (torch.float32, torch.bfloat16):
    emo.EmoSparseMoeBlock.forward = original; a, na, fige = passe(dtype)
    appliquer(emo); b, nb, _ = passe(dtype)
    ok = len(a) == len(b) and all(torch.equal(x, y) for x, y in zip(a, b))
    print(f"{dev.type} {dtype}: logits, routage et jetons identiques = {ok} ; appels d'experts {na} -> {nb} ; forward fige sur l'instance = {fige}")
    assert ok and nb < na
