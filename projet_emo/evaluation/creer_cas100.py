"""Ecrit cas_100.jsonl : 80 cas courts (5 familles x 16, meme format que cas_20) + 20 problemes longs.
Les reponses calculables sont verifiees ici par le calcul ; aucune question ne reprend cas_20 ni les exemples."""
import contextlib, io, json, re
from pathlib import Path

ICI = Path(__file__).parent
UNITES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
DIZ = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def mots(n):
    if n < 20: return UNITES[n]
    if n < 100: return DIZ[n // 10] + ("" if n % 10 == 0 else "-" + UNITES[n % 10])
    if n < 1000: return UNITES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + mots(n % 100))
    return None
def sortie(code):
    b = io.StringIO()
    with contextlib.redirect_stdout(b): exec(code, {})
    return b.getvalue().strip()

C = []
def cas(famille, question, *reponses, verif=None, solution=None):
    reponses = list(reponses)
    if verif is not None: assert str(verif) == reponses[0], (question, verif)
    if reponses[0].isdigit() and famille not in ("code", "long_calcul", "long_combine") and mots(int(reponses[0])) not in reponses + [None]:
        reponses.append(mots(int(reponses[0])))
    d = dict(id=f"{famille}_{sum(c['famille'] == famille for c in C) + 1}", famille=famille, question=question, reponses=reponses)
    if solution: d["solution"] = solution
    C.append(d)
def code(c, rep): cas("code", f"What does this Python code print? {c}", rep, verif=sortie(c))
SEM = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()

# --- faits (16)
cas("faits", "What is the largest planet in our solar system?", "Jupiter")
cas("faits", "What is the chemical symbol for sodium?", "Na")
cas("faits", "Who painted the Mona Lisa?", "Leonardo da Vinci", "da Vinci", "Leonardo")
cas("faits", "What is the capital of Canada?", "Ottawa")
cas("faits", "How many continents are there on Earth?", "7")
cas("faits", "What is the boiling point of water in degrees Celsius at sea level?", "100", "100 degrees", "100 degrees Celsius")
cas("faits", "What is the capital of Italy?", "Rome")
cas("faits", "Which planet is known as the Red Planet?", "Mars")
cas("faits", "What gas do plants absorb from the air?", "carbon dioxide", "CO2")
cas("faits", "Who developed the theory of relativity?", "Albert Einstein", "Einstein")
cas("faits", "What is the longest river in South America?", "Amazon", "the Amazon", "Amazon River", "the Amazon River")
cas("faits", "What is the capital of Spain?", "Madrid")
cas("faits", "What is the hardest natural substance?", "diamond", "diamonds")
cas("faits", "In what year did humans first land on the Moon?", "1969")
cas("faits", "What is the smallest prime number?", "2")
cas("faits", "What language is mainly spoken in Brazil?", "Portuguese")
# --- calcul (16)
cas("calcul", "What is 38 + 47?", "85", verif=38 + 47)
cas("calcul", "What is 93 - 58?", "35", verif=93 - 58)
cas("calcul", "What is 7 times 8?", "56", verif=7 * 8)
cas("calcul", "What is 81 divided by 9?", "9", verif=81 // 9)
cas("calcul", "What is 25 percent of 80?", "20", verif=25 * 80 // 100)
cas("calcul", "What is 12 squared?", "144", verif=12 ** 2)
cas("calcul", "What is 1000 - 1?", "999", verif=1000 - 1)
cas("calcul", "What is 6 times 7?", "42", verif=6 * 7)
cas("calcul", "What is 250 + 375?", "625", verif=250 + 375)
cas("calcul", "What is the square root of 81?", "9", verif=9)
cas("calcul", "What is 3 cubed?", "27", verif=3 ** 3)
cas("calcul", "What is 50 percent of 46?", "23", verif=46 // 2)
cas("calcul", "What is 11 times 11?", "121", verif=11 * 11)
cas("calcul", "What is 100 divided by 4?", "25", verif=100 // 4)
cas("calcul", "What is 64 - 29?", "35", verif=64 - 29)
cas("calcul", "What is 15 + 27 + 8?", "50", verif=15 + 27 + 8)
# --- code (16), corriges obtenus en executant le code
code("print(len('hello world'))", "11")
code("print(2 ** 5)", "32")
code("print('Hello'.upper())", "HELLO")
code("print([1, 2, 3][-1])", "3")
code("print(10 // 3)", "3")
code("print(10 % 3)", "1")
code("print(min([7, 2, 9]))", "2")
code("print('a' + 'b' * 3)", "abbb")
code("print(len([1, [2, 3], 4]))", "3")
code("print('python'[0])", "p")
code("print(int('7') + 1)", "8")
code("print(list(range(3)))", "[0, 1, 2]")
code("print('x'.join(['a', 'b']))", "axb")
code("print(sum([2, 4, 6]))", "12")
code("print(abs(-5))", "5")
code("print('banana'.count('a'))", "3")
# --- logique (16)
cas("logique", "Mary is older than John. John is older than Pete. Who is the oldest?", "Mary")
cas("logique", "All cats are animals. Tom is a cat. Is Tom an animal?", "yes")
cas("logique", "Which word does not belong with the others: red, blue, green, chair?", "chair")
cas("logique", "If today is Monday, what day was it yesterday?", "Sunday", verif=SEM[(0 - 1) % 7])
cas("logique", "What comes next in the sequence 2, 4, 6, 8?", "10", verif=10)
cas("logique", "What comes next in the sequence 1, 3, 9, 27?", "81", verif=27 * 3)
cas("logique", "Is a square a kind of rectangle?", "yes")
cas("logique", "If it is raining, the ground is wet. The ground is not wet. Is it raining?", "no")
cas("logique", "Which word does not belong with the others: dog, cat, cow, carrot?", "carrot")
cas("logique", "If today is Friday, what day will it be in four days?", "Tuesday", verif=SEM[(4 + 4) % 7])
cas("logique", "Anna sits to the left of Ben, and Ben sits to the left of Carl. Who sits in the middle?", "Ben")
cas("logique", "What is the opposite of cold?", "hot")
cas("logique", "What letter comes next in the sequence A, C, E, G?", "I", verif=chr(ord("G") + 2))
cas("logique", "Can a person be in two different cities at exactly the same time?", "no")
cas("logique", "Which month comes right after March?", "April")
cas("logique", "What comes next in the sequence 5, 10, 20, 40?", "80", verif=40 * 2)
# --- mixte (16) : deux etapes, reponse courte
cas("mixte", "How many wheels do 4 bicycles have in total?", "8", verif=4 * 2)
cas("mixte", "How many legs do 5 dogs have in total?", "20", verif=5 * 4)
cas("mixte", "How many letters are in the name of the capital of Italy?", "4", verif=len("Rome"))
cas("mixte", "How many minutes are in 2 hours?", "120", verif=2 * 60)
cas("mixte", "How many sides do 3 triangles have in total?", "9", verif=3 * 3)
cas("mixte", "What is the number of days in a week times 3?", "21", verif=7 * 3)
cas("mixte", "How many hours are in 2 days?", "48", verif=2 * 24)
cas("mixte", "What is the atomic number of oxygen plus 2?", "10", verif=8 + 2)
cas("mixte", "How many letters are in the name of the largest planet in our solar system?", "7", verif=len("Jupiter"))
cas("mixte", "How many months are there in 3 years?", "36", verif=3 * 12)
cas("mixte", "How many legs do 2 chickens and 1 cow have in total?", "8", verif=2 * 2 + 4)
cas("mixte", "How many seconds are in 3 minutes?", "180", verif=3 * 60)
cas("mixte", "How many eggs are in 2 dozen?", "24", verif=2 * 12)
cas("mixte", "What is the number of continents minus 2?", "5", verif=7 - 2)
cas("mixte", "How many fingers are on 3 hands?", "15", verif=3 * 5)
cas("mixte", "How many weeks are in 28 days?", "4", verif=28 // 7)
# --- long (20) : raisonnement ecrit puis "The answer is N." ; solution = corrige redige
def long(q, rep, verif, sol, famille="long_calcul"):
    sol += f" The answer is {rep}."
    cas(famille, q, str(rep), verif=verif, solution=sol)
    C[-1]["etapes"] = re.findall(r"= (\d+)", sol)   # nombres intermediaires attendus dans le raisonnement
long("A farmer has 3 fields with 14 cows in each field. He sells 9 cows. How many cows are left?", 33, 3 * 14 - 9,
     "The farmer has 3 x 14 = 42 cows. After selling 9 he has 42 - 9 = 33.")
long("Tom buys 4 notebooks at 3 dollars each and a pen at 2 dollars. He pays with a 20-dollar bill. How much change does he get?", 6, 20 - (4 * 3 + 2),
     "The notebooks cost 4 x 3 = 12 dollars. With the pen he spends 12 + 2 = 14 dollars. His change is 20 - 14 = 6.")
long("A train travels at 60 km per hour for 3 hours, then at 40 km per hour for 2 hours. How many km does it travel in total?", 260, 60 * 3 + 40 * 2,
     "First it travels 60 x 3 = 180 km. Then it travels 40 x 2 = 80 km. In total it travels 180 + 80 = 260.")
long("A class has 28 students. Half of them are girls. 3 of the girls are absent today. How many girls are present?", 11, 28 // 2 - 3,
     "Half of 28 is 14 girls. With 3 absent, 14 - 3 = 11 girls are present.")
long("Lisa has 5 boxes with 12 pencils in each box. She gives 17 pencils to her friends. How many pencils does she have left?", 43, 5 * 12 - 17,
     "Lisa has 5 x 12 = 60 pencils. After giving away 17 she has 60 - 17 = 43.")
long("A baker makes 8 trays of 15 cookies. He packs the cookies in bags of 6. How many bags does he fill?", 20, 8 * 15 // 6,
     "The baker makes 8 x 15 = 120 cookies. In bags of 6 that is 120 / 6 = 20 bags.")
long("A book has 240 pages. Ali reads 30 pages a day. After 5 days, how many pages are left?", 90, 240 - 30 * 5,
     "In 5 days Ali reads 30 x 5 = 150 pages. So 240 - 150 = 90 pages are left.")
long("There are 7 rows of chairs with 9 chairs in each row. 18 chairs are empty. How many chairs are taken?", 45, 7 * 9 - 18,
     "There are 7 x 9 = 63 chairs. With 18 empty, 63 - 18 = 45 chairs are taken.")
long("Mike is 3 times as old as his son. His son is 12 years old. How old will Mike be in 5 years?", 41, 3 * 12 + 5,
     "Mike is 3 x 12 = 36 years old. In 5 years he will be 36 + 5 = 41.")
long("A tank holds 500 liters and already contains 100 liters. Water flows in at 25 liters per minute. How many minutes until the tank is full?", 16, (500 - 100) // 25,
     "The tank needs 500 - 100 = 400 more liters. At 25 liters per minute that takes 400 / 25 = 16 minutes.")
def comb(q, rep, verif, sol): long(q, rep, verif, sol, "long_combine")
comb("Multiply the number of letters in the name of the capital of France by the number of legs of a spider.", 40, len("Paris") * 8,
     "The capital of France is Paris, which has 5 letters. A spider has 8 legs. 5 x 8 = 40.")
comb("What is the product of the atomic number of carbon and the atomic number of oxygen?", 48, 6 * 8,
     "Carbon has atomic number 6 and oxygen has atomic number 8. 6 x 8 = 48.")
comb("Take the number printed by this Python code and add 10: print(len('hello') * 2)", 20, len("hello") * 2 + 10,
     "len('hello') is 5, so the code prints 5 x 2 = 10. Adding 10 gives 10 + 10 = 20.")
comb("How many years passed between the end of World War II and the first Moon landing?", 24, 1969 - 1945,
     "World War II ended in 1945 and the first Moon landing was in 1969. 1969 - 1945 = 24.")
comb("Multiply the number of letters in the name of the largest planet in our solar system by the number of continents.", 49, len("Jupiter") * 7,
     "The largest planet is Jupiter, which has 7 letters. There are 7 continents. 7 x 7 = 49.")
comb("A farm has 2 spiders, 3 ducks and 1 horse. How many legs do these animals have together?", 26, 2 * 8 + 3 * 2 + 4,
     "The spiders have 2 x 8 = 16 legs, the ducks have 3 x 2 = 6 legs and the horse has 4 legs. 16 + 6 + 4 = 26.")
comb("What is the boiling point of water in degrees Celsius at sea level minus the number of hours in a day?", 76, 100 - 24,
     "Water boils at 100 degrees Celsius and a day has 24 hours. 100 - 24 = 76.")
comb("Let n be the number printed by this Python code: x = [2, 4, 6]; print(x[1] * len(x)). What is n squared?", 144, ([2, 4, 6][1] * 3) ** 2,
     "x[1] is 4 and len(x) is 3, so the code prints 4 x 3 = 12. Then 12 x 12 = 144.")
comb("Multiply the smallest prime number by the number of planets in our solar system.", 16, 2 * 8,
     "The smallest prime number is 2 and there are 8 planets. 2 x 8 = 16.")
comb("How many minutes are there in as many hours as a hexagon has sides?", 360, 6 * 60,
     "A hexagon has 6 sides, so we need 6 hours. 6 x 60 = 360.")

assert len(C) == 100 and len({c["question"] for c in C}) == 100
anciens = {json.loads(l)["question"] for l in (ICI / "cas_20.jsonl").read_text(encoding="utf-8").splitlines()}
assert not anciens & {c["question"] for c in C}, "question deja dans cas_20"
(ICI / "cas_100.jsonl").write_text("\n".join(json.dumps(c) for c in C) + "\n", encoding="utf-8")
print("100 cas ecrits, corriges calculables verifies :", {f: sum(c["famille"] == f for c in C) for f in dict.fromkeys(c["famille"] for c in C)})
