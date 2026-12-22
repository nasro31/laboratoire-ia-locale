"""Pose les cas a EMO (glouton). Score strict : la premiere ligne doit etre une des reponses acceptees.
logp = log-probabilite moyenne de la bonne reponse : signal plus fin que juste/faux."""
import json, re, sys, time
from pathlib import Path
import torch
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI.parent / "tests"))
from transformers import AutoTokenizer
from chargeur_experts import charger
EXEMPLES = [("What is the capital of Japan?", "Tokyo"), ("What is 5 + 3?", "8"),
            ("What does this Python code print? print(max([4, 9, 2]))", "9"), ("Are all birds mammals?", "no")]
DEBUT = "".join(f"Question: {q}\nAnswer: {r}\n\n" for q, r in EXEMPLES)
def net(s): return re.sub(r"\s+", " ", s.strip().strip(".!\"'`").lower())
cas = [json.loads(l) for l in (ICI / "cas_20.jsonl").read_text(encoding="utf-8").splitlines()]
assert not {c["question"] for c in cas} & {q for q, _ in EXEMPLES}
M = r"D:\Projet_EMO\modele_bf16"; tok = AutoTokenizer.from_pretrained(M); m, cache = charger(M, 4.0)
def avant(x, kv=None): return m(x, past_key_values=kv, use_cache=True, output_router_logits=False)
res, t0 = [], time.time()
with torch.no_grad():
    for c in cas:
        invite = DEBUT + f"Question: {c['question']}\nAnswer:"
        p = tok(invite, return_tensors="pt").input_ids.cuda()
        r = tok(" " + c["reponses"][0], return_tensors="pt").input_ids.cuda()
        lp = avant(torch.cat([p, r], 1)).logits[0, p.shape[1]-1:-1].float().log_softmax(-1).gather(1, r[0, :, None]).mean().item()
        x, kv, J = p, None, []
        for _ in range(24):
            o = avant(x, kv); kv = o.past_key_values; j = int(o.logits[0, -1].argmax()); J.append(j)
            if j == tok.eos_token_id or "\n" in tok.decode(J).lstrip(): break
            x = torch.tensor([[j]], device="cuda")
        rep = (tok.decode(J, skip_special_tokens=True).strip().splitlines() or [""])[0]
        ok = net(rep) in [net(a) for a in c["reponses"]]
        res.append(dict(id=c["id"], famille=c["famille"], reponse=rep, attendu=c["reponses"][0], juste=ok, logp=lp))
        print(f"{'JUSTE' if ok else 'FAUX '} {c['id']:<10} {rep!r:<40} attendu {c['reponses'][0]!r}  logp {lp:.2f}", flush=True)
for f in dict.fromkeys(c["famille"] for c in cas):
    s = [r for r in res if r["famille"] == f]; print(f"  {f}: {sum(r['juste'] for r in s)}/{len(s)}, logp moyen {sum(r['logp'] for r in s)/len(s):.2f}")
print(f"TOTAL {sum(r['juste'] for r in res)}/20, logp moyen {sum(r['logp'] for r in res)/20:.3f}, {time.time()-t0:.0f} s")
(ICI.parent / "resultats" / "eval20_reference.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
