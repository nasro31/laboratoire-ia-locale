"""Compare des groupes d'experts limites (memes invites et reglages pour toutes les strategies).

python comparer.py K [strategies...] [--cas cas_100.jsonl]
K = experts routes gardes par couche (sur 127 ; l'expert partage reste toujours). Defaut des cas : cas_20.jsonl.
strategies : tous      -> routeur libre, sans masque (reference)
             question  -> les K plus choisis par le routeur libre sur les jetons de la question (pas les exemples)
             hasard    -> K au hasard par couche (graine fixe par cas)
             evolutif  -> part de "question", puis le groupe est recalcule apres chaque jeton genere,
                          d'apres les choix du routeur non masque (sans retour arriere ni recalcul du cache KV)
             oracle_ref     -> (apres coup) les K plus choisis par le routeur libre sur la question + la reponse
                               generee par la reference tous experts (lue dans resultats/<nom>_groupes_K127_tous.json)
             oracle_corrige -> (apres coup) idem sur la question + le corrige (reponse courte ou solution redigee).
                               Borne optimiste : le groupe voit la bonne reponse, et logp est mesure sur ce meme corrige.
             proba          -> comme question, mais classement par probabilite cumulee du routeur (sans egalites)
             --poids-origine : poids des experts choisis = softmax sur les 127 (comme sans masque) au lieu du
                               softmax sur le seul groupe, qui deformait les poids (diagnostic_K.py, 20/12)
             evolutif_kvN   -> evolutif + retour au cache KV : des que SEUIL_KV experts sont entres dans le groupe
             evolutif_kvtout   (total des couches) depuis le dernier retour, les N derniers jetons generes (ou toute
                               la reponse) sont retires du cache KV et recalcules avec le nouveau groupe (memes jetons).
Le masque met -inf sur les experts exclus AVANT le softmax : EMO choisit ses 7 experts routes dans le groupe.
Cas courts : premiere ligne = une reponse acceptee. Cas "long_*" : raisonnement ecrit, juste si "The answer is N" = N ; etapes = nombres intermediaires du corrige retrouves dans la reponse.
logp = log-probabilite moyenne du corrige (reponse courte, ou solution redigee pour "long"), avec le groupe de depart.
"""
import json, random, re, sys, time
from pathlib import Path
import torch
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI.parent / "tests"))
from transformers import AutoTokenizer
import inspect, textwrap
import torch.nn.functional as F
import chargeur_experts as ch
from chargeur_experts import charger
from emo_src import modeling_emo as emo

# Copie exacte de evaluer.py (l'importer chargerait le modele une seconde fois)
EXEMPLES = [("What is the capital of Japan?", "Tokyo"), ("What is 5 + 3?", "8"),
            ("What does this Python code print? print(max([4, 9, 2]))", "9"), ("Are all birds mammals?", "no")]
DEBUT = "".join(f"Question: {q}\nAnswer: {r}\n\n" for q, r in EXEMPLES)
EXEMPLES_LONG = [
    ("A shop has 12 apples. It sells 5 and then buys 8 more. How many apples does it have now?",
     "The shop starts with 12 apples. After selling 5 it has 12 - 5 = 7. After buying 8 more it has 7 + 8 = 15. The answer is 15."),
    ("Sara reads 6 pages a day for 4 days, then 10 pages on the fifth day. How many pages does she read in total?",
     "In 4 days she reads 6 x 4 = 24 pages. With the fifth day she reads 24 + 10 = 34 pages. The answer is 34.")]
DEBUT_LONG = "".join(f"Question: {q}\nAnswer: {r}\n\n" for q, r in EXEMPLES_LONG)
def net(s): return re.sub(r"\s+", " ", s.strip().strip(".!\"'`").lower())
def final(s):
    """Dernier nombre apres le dernier "answer is" ; a defaut, dernier nombre de la reponse (regle du 20/12)."""
    i = s.lower().rfind("answer is"); queue = s[i:] if i >= 0 else s
    n = re.findall(r"-?\d[\d,]*(?:\.\d+)?", queue)
    return n[-1].replace(",", "") if n else None

args = sys.argv[1:]; fichier = "cas_20.jsonl"; CACHE = 4.0       # --cache G : Gio du cache d'experts sur la carte
if "--cache" in args: i = args.index("--cache"); CACHE = float(args[i + 1]); del args[i:i + 2]
if "--cas" in args: i = args.index("--cas"); fichier = args[i + 1]; del args[i:i + 2]
ORIG = "--poids-origine" in args                    # poids des experts = softmax sur les 127 (diagnostic du 20/12)
if ORIG: args.remove("--poids-origine")
K = int(args[0]); STRATS = args[1:] or ["question", "hasard", "evolutif"]
SEUIL_KV = 16                                # fixe le 20/12 AVANT l'essai : experts entres dans le groupe, toutes couches
cas = [json.loads(l) for l in (ICI / fichier).read_text(encoding="utf-8").splitlines()]
assert not {c["question"] for c in cas} & {q for q, _ in EXEMPLES + EXEMPLES_LONG}
nom = "eval20" if fichier == "cas_20.jsonl" else Path(fichier).stem.replace("cas_", "eval")
REF = {}
if "oracle_ref" in STRATS:                   # reponses de la reference tous experts, memes invites et reglages
    fr = ICI.parent / "resultats" / f"{nom}_groupes_K127_tous.json"
    REF = {r["id"]: r["reponse"] for r in json.loads(fr.read_text(encoding="utf-8"))["strategies"]["tous"]["cas"]}
    assert set(REF) == {c["id"] for c in cas}, "reference incomplete"
# --poids-origine : les experts restent choisis dans le groupe (logits masques), mais leur poids est lu dans le
# softmax des logits d'origine (comme sans masque). Sans masque (gate.brut None), calcul identique a l'origine.
ANCIEN = """        routing_weights_standard, selected_experts_standard = torch.topk(
            routing_weights_standard, self.top_k - self.num_shared_experts, dim=-1
        )"""
NOUVEAU = """        _, selected_experts_standard = torch.topk(
            routing_weights_standard, self.top_k - self.num_shared_experts, dim=-1
        )
        _src = routing_weights_standard if self.gate.brut is None else F.softmax(
            self.gate.brut[:, : -self.num_shared_experts], dim=1, dtype=torch.float)
        routing_weights_standard = _src.gather(1, selected_experts_standard)"""


def _forward_poids_origine():
    src = textwrap.dedent(inspect.getsource(emo.EmoSparseMoeBlock.forward))
    if src.count(ch.BOUCLE) != 1 or src.count(ANCIEN) != 1:
        raise RuntimeError("Le code d'EMO a change : poids d'origine non appliques.")
    ns = dict(vars(emo))
    exec(src.replace(ch.BOUCLE, "for expert_idx in selected_experts.unique().tolist():").replace(ANCIEN, NOUVEAU), ns)
    return ns["forward"]


if ORIG: ch._forward_rapide = _forward_poids_origine   # lu par charger() pour toutes les couches
M = r"D:\Projet_EMO\modele_bf16"; tok = AutoTokenizer.from_pretrained(M); m, cache = charger(M, CACHE)
print(f"cache {CACHE:g} Gio = {cache.places} experts", flush=True)
couches = [c.mlp for c in m.model.layers]
NR = couches[0].num_experts - couches[0].num_shared_experts          # 127 experts routes
KR = couches[0].top_k - couches[0].num_shared_experts                # 7 choisis par jeton


class Porte(torch.nn.Module):
    """Enveloppe le routeur : note le top-7 libre (non masque) puis applique le masque du groupe."""
    def __init__(self, gate):
        super().__init__(); self.gate, self.masque, self.libre, self.proba, self.brut = gate, None, None, None, None
    def forward(self, x):
        l = self.gate(x)
        self.libre = l[:, :NR].topk(KR, dim=-1).indices
        self.proba = F.softmax(l[:, :NR].float(), dim=-1)          # probabilites du routeur libre (strategie proba)
        self.brut = l if (ORIG and self.masque is not None) else None
        return l if self.masque is None else l + self.masque


portes = []
for mlp in couches:
    mlp.gate = Porte(mlp.gate); portes.append(mlp.gate)


def fixer(groupes):
    """groupes : liste (une par couche) d'indices gardes, ou None pour tous les experts."""
    for p, g in zip(portes, groupes or [None] * len(portes)):
        if g is None: p.masque = None; continue
        mk = torch.full((NR + 1,), float("-inf"), device="cuda", dtype=torch.bfloat16)
        mk[torch.as_tensor(g, device="cuda")] = 0; mk[NR:] = 0       # l'expert partage reste
        p.masque = mk


def compter(cpt, depuis=0):
    for c, p in zip(cpt, portes): c += torch.bincount(p.libre[depuis:].flatten(), minlength=NR).cpu()


def top(cpt): return [c.topk(K).indices.tolist() for c in cpt]


def avant(x, kv=None): return m(x, past_key_values=kv, use_cache=True, output_router_logits=False)


N0 = {False: len(tok(DEBUT).input_ids), True: len(tok(DEBUT_LONG).input_ids)}
tout = {}
with torch.no_grad():
    for strat in STRATS:
        res, t0 = [], time.time(); torch.cuda.reset_peak_memory_stats()
        for i, c in enumerate(cas):
            tc = time.time(); lng = c["famille"].startswith("long"); debut = DEBUT_LONG if lng else DEBUT
            p = tok(debut + f"Question: {c['question']}\nAnswer:", return_tensors="pt").input_ids.cuda()
            assert p[0, :N0[lng]].tolist() == tok(debut).input_ids, "decoupage des exemples change"
            r = tok(" " + (c["solution"] if lng else c["reponses"][0]), return_tensors="pt").input_ids.cuda()
            cpt = [torch.zeros(NR, dtype=torch.long) for _ in portes]
            if strat == "tous":
                groupes = None
            elif strat == "hasard":
                rnd = random.Random(1000 + i); groupes = [rnd.sample(range(NR), K) for _ in portes]
            elif strat.startswith("oracle"):         # passage libre sur invite + reponse connue apres coup
                texte = REF[c["id"]] if strat == "oracle_ref" else (c["solution"] if lng else c["reponses"][0])
                a = tok(" " + texte, return_tensors="pt").input_ids.cuda()
                fixer(None); avant(torch.cat([p, a], 1)); compter(cpt, N0[lng]); groupes = top(cpt)
            elif strat == "proba":                   # passage libre ; classement par probabilite cumulee (sans egalites)
                fixer(None); avant(p)
                groupes = [q.proba[N0[lng]:].sum(0).cpu().topk(K).indices.tolist() for q in portes]
            else:                                    # passage libre sur l'invite pour choisir le groupe
                fixer(None); avant(p); compter(cpt, N0[lng]); groupes = top(cpt)
            fixer(groupes); ch0 = cache.charges
            lp = avant(torch.cat([p, r], 1)).logits[0, p.shape[1]-1:-1].float().log_softmax(-1).gather(1, r[0, :, None]).mean().item()
            x, kv, J, changes = p, None, [], 0; tg = time.time(); chg = cache.charges
            depuis = recalcules = retours = 0
            vus = [set(g) for g in groupes] if groupes else None
            for _ in range(110 if lng else 24):
                o = avant(x, kv); kv = o.past_key_values; j = int(o.logits[0, -1].argmax()); J.append(j)
                if j == tok.eos_token_id or "\n" in tok.decode(J).lstrip(): break
                x = torch.tensor([[j]], device="cuda")
                if strat.startswith("evolutif"):
                    compter(cpt, -1); nv = top(cpt)           # -1 : seul le dernier jeton compte (pas les recalcules)
                    d = sum(len(set(a) - set(b)) for a, b in zip(nv, groupes)); changes += d; depuis += d
                    groupes = nv; fixer(groupes)
                    for v, g in zip(vus, groupes): v |= set(g)
                    if strat.startswith("evolutif_kv") and depuis >= SEUIL_KV:
                        # Le cache KV contient l'invite + J[:-1]. On retire les n derniers jetons generes et on
                        # les recalcule avec le nouveau groupe, dans le meme passage que le jeton j (memes jetons).
                        nk = strat[len("evolutif_kv"):]; n = len(J) - 1 if nk == "tout" else min(int(nk), len(J) - 1)
                        if n > 0:
                            kv.crop(kv.get_seq_length() - n); x = torch.tensor([J[-1 - n:]], device="cuda")
                            recalcules += n; retours += 1
                        depuis = 0
            rep = (tok.decode(J, skip_special_tokens=True).strip().splitlines() or [""])[0]
            ok = final(rep) == c["reponses"][0] if lng else net(rep) in [net(a) for a in c["reponses"]]
            et = [e for e in c.get("etapes", []) if re.search(rf"(?<![\d.]){e}(?![\d])", rep)]
            res.append(dict(id=c["id"], famille=c["famille"], reponse=rep, attendu=c["reponses"][0], juste=ok,
                            etapes=f"{len(et)}/{len(c['etapes'])}" if "etapes" in c else None,
                            logp=lp, jetons=len(J), secondes=time.time() - tc,
                            secondes_generation=time.time() - tg, charges_generation=cache.charges - chg,
                            experts_groupe=sum(len(v) for v in vus) if vus else None,
                            entrees_groupe=changes, charges_cache=cache.charges - ch0,
                            jetons_recalcules=recalcules, retours_kv=retours))
            print(f"[{strat}] {'JUSTE' if ok else 'FAUX '} {c['id']:<10} {rep[-60:]!r:<62} attendu {c['reponses'][0]!r}  logp {lp:.2f}", flush=True)
        fixer(None)
        resume = {f: dict(justes=sum(r["juste"] for r in res if r["famille"] == f), n=sum(r["famille"] == f for r in res),
                          logp=sum(r["logp"] for r in res if r["famille"] == f) / sum(r["famille"] == f for r in res))
                  for f in dict.fromkeys(c["famille"] for c in cas)}
        tot = dict(justes=sum(r["juste"] for r in res), n=len(res), logp=sum(r["logp"] for r in res) / len(res),
                   secondes=time.time() - t0, pic_carte_gio=torch.cuda.max_memory_allocated() / 2**30,
                   pic_reserve_gio=torch.cuda.max_memory_reserved() / 2**30, cache_gio=CACHE, places=cache.places,
                   jetons=sum(r["jetons"] for r in res), secondes_generation=sum(r["secondes_generation"] for r in res),
                   charges_generation=sum(r["charges_generation"] for r in res),
                   jetons_recalcules=sum(r["jetons_recalcules"] for r in res), retours_kv=sum(r["retours_kv"] for r in res))
        print(f"== {strat} K={K} : {tot['justes']}/{len(res)}, logp {tot['logp']:.3f}, {tot['secondes']:.0f} s  "
              + ", ".join(f"{f} {v['justes']}/{v['n']} ({v['logp']:.2f})" for f, v in resume.items()), flush=True)
        tout[strat] = dict(cas=res, familles=resume, total=tot)
out = ICI.parent / "resultats" / f"{nom}_groupes_K{K}_{'_'.join(STRATS)}{'' if CACHE == 4.0 else f'_cache{CACHE:g}'}{'_poidsorig' if ORIG else ''}.json"
out.write_text(json.dumps(dict(K=K, sur=NR, cas=fichier, strategies=tout), indent=1), encoding="utf-8")
print("ecrit", out)
