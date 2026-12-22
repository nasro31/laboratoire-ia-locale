"""Diagnostic de l'anomalie du 20/12 : avec le groupe "question", la log-probabilite baisse quand K monte (16 -> 32).

python diagnostic_K.py [--cache G] [--cas cas_100.jsonl]
Memes invites que comparer.py. Pour chaque cas : un passage libre sur l'invite (compte + probabilites du routeur
sur les jetons de la question), puis la log-probabilite du corrige pour chaque variante x K :
  compte       -> les K plus choisis (classement actuel de comparer.py ; egalites a 0 possibles)
  proba        -> les K de plus grande probabilite cumulee du routeur (pas d'egalite)
  compte_brut  -> groupe "compte", mais poids des experts = probabilites d'origine (softmax sur les 127),
                  au lieu du softmax sur le seul groupe (masque -inf) qui gonfle les poids quand K est petit
Releve aussi, par K, le nombre moyen d'experts du groupe "compte" qui n'ont jamais ete choisis sur la question.
"""
import inspect, json, sys, textwrap, time
from pathlib import Path
import torch, torch.nn.functional as F
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI.parent / "tests"))
from transformers import AutoTokenizer
import chargeur_experts as ch
from emo_src import modeling_emo as emo

# Copie exacte des invites de comparer.py
EXEMPLES = [("What is the capital of Japan?", "Tokyo"), ("What is 5 + 3?", "8"),
            ("What does this Python code print? print(max([4, 9, 2]))", "9"), ("Are all birds mammals?", "no")]
DEBUT = "".join(f"Question: {q}\nAnswer: {r}\n\n" for q, r in EXEMPLES)
EXEMPLES_LONG = [
    ("A shop has 12 apples. It sells 5 and then buys 8 more. How many apples does it have now?",
     "The shop starts with 12 apples. After selling 5 it has 12 - 5 = 7. After buying 8 more it has 7 + 8 = 15. The answer is 15."),
    ("Sara reads 6 pages a day for 4 days, then 10 pages on the fifth day. How many pages does she read in total?",
     "In 4 days she reads 6 x 4 = 24 pages. With the fifth day she reads 24 + 10 = 34 pages. The answer is 34.")]
DEBUT_LONG = "".join(f"Question: {q}\nAnswer: {r}\n\n" for q, r in EXEMPLES_LONG)

args = sys.argv[1:]; fichier = "cas_100.jsonl"; CACHE = 4.0
if "--cache" in args: i = args.index("--cache"); CACHE = float(args[i + 1]); del args[i:i + 2]
if "--cas" in args: i = args.index("--cas"); fichier = args[i + 1]; del args[i:i + 2]
KS = [16, 32, 64]; VARIANTES = ["compte", "proba", "compte_brut"]

# Variante du forward : l'indice des experts vient des logits masques (comme avant), mais si gate.brut est pose,
# le poids est lu dans le softmax des logits d'origine. Sans gate.brut, resultat identique au forward d'origine.
ANCIEN = """        routing_weights_standard, selected_experts_standard = torch.topk(
            routing_weights_standard, self.top_k - self.num_shared_experts, dim=-1
        )"""
NOUVEAU = """        _, selected_experts_standard = torch.topk(
            routing_weights_standard, self.top_k - self.num_shared_experts, dim=-1
        )
        _src = routing_weights_standard if self.gate.brut is None else F.softmax(
            self.gate.brut[:, : -self.num_shared_experts], dim=1, dtype=torch.float)
        routing_weights_standard = _src.gather(1, selected_experts_standard)"""


def forward_diag():
    src = textwrap.dedent(inspect.getsource(emo.EmoSparseMoeBlock.forward))
    if src.count(ch.BOUCLE) != 1 or src.count(ANCIEN) != 1:
        raise RuntimeError("Le code d'EMO a change : diagnostic non applique.")
    ns = dict(vars(emo))
    exec(src.replace(ch.BOUCLE, "for expert_idx in selected_experts.unique().tolist():").replace(ANCIEN, NOUVEAU), ns)
    return ns["forward"]


ch._forward_rapide = forward_diag                     # utilise par charger() pour toutes les couches
cas = [json.loads(l) for l in (ICI / fichier).read_text(encoding="utf-8").splitlines()]
M = r"D:\Projet_EMO\modele_bf16"; tok = AutoTokenizer.from_pretrained(M); m, cache = ch.charger(M, CACHE)
couches = [c.mlp for c in m.model.layers]
NR = couches[0].num_experts - couches[0].num_shared_experts; KR = couches[0].top_k - couches[0].num_shared_experts


class Porte(torch.nn.Module):
    def __init__(self, gate):
        super().__init__(); self.gate, self.masque, self.libre, self.proba, self.brut = gate, None, None, None, None
        self.garder_brut = False
    def forward(self, x):
        l = self.gate(x)
        self.libre = l[:, :NR].topk(KR, dim=-1).indices
        self.proba = F.softmax(l[:, :NR].float(), dim=-1)
        self.brut = l if (self.garder_brut and self.masque is not None) else None
        return l if self.masque is None else l + self.masque


portes = []
for mlp in couches:
    mlp.gate = Porte(mlp.gate); portes.append(mlp.gate)


def fixer(groupes, brut=False):
    for p, g in zip(portes, groupes or [None] * len(portes)):
        p.garder_brut = brut
        if g is None: p.masque = None; continue
        mk = torch.full((NR + 1,), float("-inf"), device="cuda", dtype=torch.bfloat16)
        mk[torch.as_tensor(g, device="cuda")] = 0; mk[NR:] = 0
        p.masque = mk


def logp(p, r):
    return m(torch.cat([p, r], 1), use_cache=False).logits[0, p.shape[1]-1:-1].float().log_softmax(-1).gather(1, r[0, :, None]).mean().item()


N0 = {False: len(tok(DEBUT).input_ids), True: len(tok(DEBUT_LONG).input_ids)}
res, t0 = [], time.time()
with torch.no_grad():
    for i, c in enumerate(cas):
        lng = c["famille"].startswith("long"); debut = DEBUT_LONG if lng else DEBUT
        p = tok(debut + f"Question: {c['question']}\nAnswer:", return_tensors="pt").input_ids.cuda()
        assert p[0, :N0[lng]].tolist() == tok(debut).input_ids
        r = tok(" " + (c["solution"] if lng else c["reponses"][0]), return_tensors="pt").input_ids.cuda()
        fixer(None); lp_tous = logp(p, r)                      # reference sans masque (meme passage pour tous)
        fixer(None); m(p, use_cache=False)
        cpt = [torch.bincount(q.libre[N0[lng]:].flatten(), minlength=NR).cpu() for q in portes]
        prb = [q.proba[N0[lng]:].sum(0).cpu() for q in portes]
        d = dict(id=c["id"], famille=c["famille"], jetons_question=p.shape[1] - N0[lng], tous=lp_tous,
                 choisis_une_fois=sum(int((x > 0).sum()) for x in cpt) / len(cpt))
        for K in KS:
            g_cpt = [x.topk(K).indices.tolist() for x in cpt]
            g_prb = [x.topk(K).indices.tolist() for x in prb]
            d[f"zero_K{K}"] = sum(int((x[g] == 0).sum()) for x, g in zip(cpt, g_cpt)) / len(cpt)
            d[f"commun_K{K}"] = sum(len(set(a) & set(b)) for a, b in zip(g_cpt, g_prb)) / len(cpt)
            fixer(g_cpt); d[f"compte_K{K}"] = logp(p, r)
            fixer(g_prb); d[f"proba_K{K}"] = logp(p, r)
            fixer(g_cpt, brut=True); d[f"compte_brut_K{K}"] = logp(p, r)
        fixer(None); res.append(d)
        print(f"{i+1:3}/{len(cas)} {c['id']:<14} tous {lp_tous:.2f} | " + " | ".join(
            f"K{K} c {d[f'compte_K{K}']:.2f} p {d[f'proba_K{K}']:.2f} b {d[f'compte_brut_K{K}']:.2f} z {d[f'zero_K{K}']:.1f}" for K in KS),
            f"{time.time()-t0:.0f}s", flush=True)
moy = lambda k: sum(d[k] for d in res) / len(res)
resume = dict(tous=moy("tous"), choisis_une_fois=moy("choisis_une_fois"), jetons_question=moy("jetons_question"),
              **{f"{v}_K{K}": moy(f"{v}_K{K}") for v in VARIANTES for K in KS},
              **{f"zero_K{K}": moy(f"zero_K{K}") for K in KS}, **{f"commun_K{K}": moy(f"commun_K{K}") for K in KS})
print("== moyenne logp : tous %.3f" % resume["tous"])
for v in VARIANTES: print(f"== {v:12} " + "  ".join(f"K{K} {resume[f'{v}_K{K}']:.3f}" for K in KS))
print("== experts choisis au moins une fois sur la question, par couche : %.1f (question %.1f jetons)" % (resume["choisis_une_fois"], resume["jetons_question"]))
print("== experts a 0 choix dans le groupe 'compte', par couche : " + "  ".join(f"K{K} {resume[f'zero_K{K}']:.1f}" for K in KS))
print("== experts communs compte/proba, par couche : " + "  ".join(f"K{K} {resume[f'commun_K{K}']:.1f}" for K in KS))
out = ICI.parent / "resultats" / f"diagnostic_K_{Path(fichier).stem}.json"
out.write_text(json.dumps(dict(cas=fichier, cache=CACHE, resume=resume, detail=res), indent=1), encoding="utf-8")
print("ecrit", out, f"{time.time()-t0:.0f} s")
