"""Ecrit cas_20.jsonl : 5 familles de 4 questions. Les reponses calculables sont verifiees ici par le calcul."""
import contextlib, io, json
from pathlib import Path
def sortie(code):
    b = io.StringIO()
    with contextlib.redirect_stdout(b): exec(code, {})
    return b.getvalue().strip()
C = []
def cas(famille, question, *reponses, verif=None):
    if verif is not None: assert str(verif) == reponses[0], (question, verif)
    C.append(dict(id=f"{famille}_{sum(c['famille']==famille for c in C)+1}", famille=famille, question=question, reponses=list(reponses)))
def code(c, rep): cas("code", f"What does this Python code print? {c}", rep, verif=sortie(c))

cas("faits", "What is the capital of Australia?", "Canberra")
cas("faits", "What is the chemical symbol for gold?", "Au")
cas("faits", "Who wrote the play Romeo and Juliet?", "William Shakespeare", "Shakespeare")
cas("faits", "In what year did World War II end?", "1945")
cas("calcul", "What is 17 + 26?", "43", verif=17 + 26)
cas("calcul", "What is 9 times 12?", "108", verif=9 * 12)
cas("calcul", "What is 144 divided by 6?", "24", verif=144 // 6)
cas("calcul", "What is 15 percent of 200?", "30", verif=15 * 200 // 100)
code("print(len('banana'))", "6")
code("print(sum(range(5)))", "10")
code("print('abc'[::-1])", "cba")
code("print(sorted([3, 1, 2])[0])", "1")
cas("logique", "Tom is taller than Ann. Ann is taller than Sue. Who is the shortest?", "Sue")
cas("logique", "All roses are flowers. All flowers need water. Do all roses need water?", "yes", "yes, all roses need water")
cas("logique", "Which word does not belong with the others: apple, banana, hammer, pear?", "hammer")
cas("logique", "If today is Wednesday, what day will it be in three days?", "Saturday",
    verif="Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()[(2 + 3) % 7])
cas("mixte", "How many legs do 3 spiders have in total?", "24", "twenty-four", verif=3 * 8)
cas("mixte", "How many letters are in the name of the capital of France?", "5", "five", verif=len("Paris"))
cas("mixte", "What is the atomic number of carbon plus 4?", "10", "ten", verif=6 + 4)
cas("mixte", "How many days are there in 2 weeks and 3 days?", "17", "seventeen", verif=2 * 7 + 3)
assert len(C) == 20 and len({c["question"] for c in C}) == 20
Path(__file__).with_name("cas_20.jsonl").write_text("\n".join(json.dumps(c) for c in C) + "\n", encoding="utf-8")
print("20 cas ecrits, corriges calculables verifies")
