"""Ecrit cas_longs60.jsonl : 60 problemes longs (40 long_calcul + 20 long_combine), meme format que les longs de cas_100.
Les reponses sont verifiees ici par le calcul ; aucune question ne reprend cas_20, cas_100 ni les exemples de l'invite.
Cree le 20/12/2026 pour confirmer l'evolutif + retour au cache KV (N=4) ; jeu fige une fois ecrit (empreinte dans FAISABILITE.md)."""
import json, re
from pathlib import Path

ICI = Path(__file__).parent
C = []


def long(q, rep, verif, sol, famille="long_calcul"):
    assert verif == rep, (q, verif, rep)
    sol += f" The answer is {rep}."
    n = sum(c["famille"] == famille for c in C) + 1
    C.append(dict(id=f"{famille}_{n}", famille=famille, question=q, reponses=[str(rep)], solution=sol,
                  etapes=re.findall(r"= (\d+)", sol)))


def comb(q, rep, verif, sol): long(q, rep, verif, sol, "long_combine")


# --- long_calcul (40)
long("A library has 6 shelves with 35 books on each shelf. 48 books are borrowed. How many books are still on the shelves?", 162, 6 * 35 - 48,
     "The library has 6 x 35 = 210 books. After 48 are borrowed, 210 - 48 = 162 are left.")
long("A bus carries 42 passengers. At the first stop 15 get off and 9 get on. At the second stop 11 get off. How many passengers are on the bus now?", 25, 42 - 15 + 9 - 11,
     "After the first stop there are 42 - 15 = 27, then 27 + 9 = 36 passengers. After the second stop there are 36 - 11 = 25.")
long("A box of chocolates has 4 rows of 6 chocolates. Emma eats 5 chocolates and her brother eats 7. How many chocolates are left?", 12, 4 * 6 - (5 + 7),
     "The box has 4 x 6 = 24 chocolates. Together they eat 5 + 7 = 12. So 24 - 12 = 12 are left.")
long("A car uses 8 liters of fuel for every 100 km. How many liters does it use for a trip of 600 km?", 48, 600 // 100 * 8,
     "600 km is 600 / 100 = 6 times 100 km. It uses 6 x 8 = 48 liters.")
long("Sam earns 12 dollars an hour. He works 7 hours on Monday and 5 hours on Tuesday. How much does he earn in total?", 144, (7 + 5) * 12,
     "He works 7 + 5 = 12 hours. He earns 12 x 12 = 144 dollars.")
long("A garden has 9 rows of 16 tulips. A storm destroys 37 tulips. How many tulips survive?", 107, 9 * 16 - 37,
     "The garden has 9 x 16 = 144 tulips. After the storm, 144 - 37 = 107 survive.")
long("A school orders 5 boxes of 48 pencils and gives the same number of pencils to each of 8 classes. How many pencils does each class get?", 30, 5 * 48 // 8,
     "The school has 5 x 48 = 240 pencils. Each class gets 240 / 8 = 30.")
long("A recipe needs 3 eggs for 12 pancakes. How many eggs are needed for 48 pancakes?", 12, 48 // 12 * 3,
     "48 pancakes is 48 / 12 = 4 times the recipe. That needs 4 x 3 = 12 eggs.")
long("A movie starts at 7:00 pm and lasts 135 minutes. How many minutes after 9:00 pm does it end?", 15, 135 - 2 * 60,
     "From 7:00 pm to 9:00 pm is 2 x 60 = 120 minutes. The movie lasts 135 - 120 = 15 minutes more.")
long("A shop sells apples at 2 dollars per kilogram and pears at 3 dollars per kilogram. Nina buys 5 kilograms of apples and 4 kilograms of pears. How much does she pay?", 22, 5 * 2 + 4 * 3,
     "The apples cost 5 x 2 = 10 dollars and the pears cost 4 x 3 = 12 dollars. She pays 10 + 12 = 22.")
long("A swimming pool is 25 meters long. Leo swims 18 lengths and then 50 more meters. How many meters does he swim?", 500, 18 * 25 + 50,
     "18 lengths are 18 x 25 = 450 meters. With 50 more he swims 450 + 50 = 500.")
long("A factory makes 125 toys per hour. It works 8 hours a day. How many toys does it make in 3 days?", 3000, 125 * 8 * 3,
     "In one day it makes 125 x 8 = 1000 toys. In 3 days it makes 1000 x 3 = 3000.")
long("Jake has 90 marbles. He gives one third of them to his sister and then loses 7. How many marbles does he have?", 53, 90 - 90 // 3 - 7,
     "One third of 90 is 90 / 3 = 30. He keeps 90 - 30 = 60, then after losing 7 he has 60 - 7 = 53.")
long("A rectangle is 14 cm long and 9 cm wide. What is its perimeter in cm?", 46, 2 * (14 + 9),
     "Length plus width is 14 + 9 = 23 cm. The perimeter is 2 x 23 = 46.")
long("A room is 8 meters long and 6 meters wide. Carpet costs 5 dollars per square meter. How much does it cost to carpet the room?", 240, 8 * 6 * 5,
     "The room has 8 x 6 = 48 square meters. The carpet costs 48 x 5 = 240 dollars.")
long("Kim wants a bike that costs 180 dollars. She already has 30 dollars and saves 15 dollars a week. How many weeks does she need?", 10, (180 - 30) // 15,
     "She still needs 180 - 30 = 150 dollars. At 15 dollars a week that takes 150 / 15 = 10 weeks.")
long("A hotel has 12 floors with 18 rooms on each floor. 47 rooms are empty. How many rooms are occupied?", 169, 12 * 18 - 47,
     "The hotel has 12 x 18 = 216 rooms. With 47 empty, 216 - 47 = 169 are occupied.")
long("A runner runs 5 km every weekday and 12 km on Saturday. She rests on Sunday. How many km does she run in a week?", 37, 5 * 5 + 12,
     "On the 5 weekdays she runs 5 x 5 = 25 km. With Saturday she runs 25 + 12 = 37 km.")
long("A pack of 6 juice bottles costs 9 dollars. How much do 30 bottles cost?", 45, 30 // 6 * 9,
     "30 bottles are 30 / 6 = 5 packs. They cost 5 x 9 = 45 dollars.")
long("There are 144 students going on a trip. Each bus holds 40 students. How many buses are needed?", 4, -(-144 // 40),
     "3 buses hold 3 x 40 = 120 students, so 144 - 120 = 24 students need one more bus. That makes 3 + 1 = 4 buses.")
long("Peter is 8 years old. His sister is twice his age, and their father is 30 years older than his sister. How old is the father?", 46, 8 * 2 + 30,
     "His sister is 8 x 2 = 16 years old. The father is 16 + 30 = 46.")
long("A farmer collects 36 eggs a day. He sells them in boxes of 12. How many boxes does he sell in a week?", 21, 36 * 7 // 12,
     "In a week he collects 36 x 7 = 252 eggs. That fills 252 / 12 = 21 boxes.")
long("A printer prints 18 pages per minute. How many minutes does it take to print 6 copies of a 45-page report?", 15, 6 * 45 // 18,
     "There are 6 x 45 = 270 pages to print. At 18 pages per minute that takes 270 / 18 = 15 minutes.")
long("A store had 250 shirts. It sold 85 on Monday and 67 on Tuesday. How many shirts are left?", 98, 250 - (85 + 67),
     "It sold 85 + 67 = 152 shirts. So 250 - 152 = 98 are left.")
long("A cyclist rides 18 km per hour. How far does she ride in 2 hours and 30 minutes?", 45, 18 * 2 + 18 // 2,
     "In 2 hours she rides 18 x 2 = 36 km. In 30 minutes she rides 18 / 2 = 9 km. In total 36 + 9 = 45 km.")
long("A bag has 24 red marbles and twice as many blue marbles. How many marbles are in the bag?", 72, 24 + 24 * 2,
     "There are 24 x 2 = 48 blue marbles. In total there are 24 + 48 = 72 marbles.")
long("Anna buys 3 shirts at 15 dollars each and 2 pairs of pants at 25 dollars each. How much does she spend?", 95, 3 * 15 + 2 * 25,
     "The shirts cost 3 x 15 = 45 dollars and the pants cost 2 x 25 = 50 dollars. She spends 45 + 50 = 95.")
long("A wall needs 4 liters of paint for every 10 square meters. How many liters are needed for a wall of 60 square meters?", 24, 60 // 10 * 4,
     "60 square meters is 60 / 10 = 6 times 10 square meters. That needs 6 x 4 = 24 liters.")
long("A concert hall has 1200 seats. Three quarters of the seats are sold. How many seats are not sold?", 300, 1200 - 3 * (1200 // 4),
     "One quarter of 1200 is 1200 / 4 = 300. Three quarters is 3 x 300 = 900 seats sold, so 1200 - 900 = 300 are not sold.")
long("A gardener plants 7 trees in each of 13 rows and then 9 more trees. How many trees does he plant?", 100, 7 * 13 + 9,
     "The rows have 7 x 13 = 91 trees. With 9 more he plants 91 + 9 = 100.")
long("Maria fills 4 bottles of 750 ml each, then 350 ml spills. How many ml of water are left?", 2650, 4 * 750 - 350,
     "The bottles hold 4 x 750 = 3000 ml. After the spill, 3000 - 350 = 2650 ml are left.")
long("A train leaves at 8:15 am and arrives at 11:45 am. How many minutes does the trip last?", 210, 3 * 60 + 30,
     "From 8:15 to 11:15 is 3 x 60 = 180 minutes, and from 11:15 to 11:45 is 30 more. 180 + 30 = 210.")
long("A shop gives a 20 percent discount on a jacket that costs 80 dollars. What is the new price in dollars?", 64, 80 - 80 * 20 // 100,
     "The discount is 80 x 20 / 100 = 16 dollars. The new price is 80 - 16 = 64.")
long("A teacher has 64 stickers and 8 students. She keeps 16 stickers and shares the rest equally among the students. How many stickers does each student get?", 6, (64 - 16) // 8,
     "She shares 64 - 16 = 48 stickers. Each student gets 48 / 8 = 6.")
long("A frog jumps 3 meters forward and then 1 meter back every minute. How far from the start is it after 9 minutes?", 18, (3 - 1) * 9,
     "Each minute it moves 3 - 1 = 2 meters forward. After 9 minutes it is 9 x 2 = 18 meters away.")
long("An empty box weighs 3 kg. Ben puts 12 books of 2 kg each into it. How much does the full box weigh in kg?", 27, 12 * 2 + 3,
     "The books weigh 12 x 2 = 24 kg. The full box weighs 24 + 3 = 27 kg.")
long("A family has to drive 320 km. They drive 95 km before lunch and 140 km after lunch. How many km are left?", 85, 320 - (95 + 140),
     "They drive 95 + 140 = 235 km. So 320 - 235 = 85 km are left.")
long("Olivia has 3 times as many stamps as Noah. Noah has 25 stamps. How many stamps do they have together?", 100, 25 * 3 + 25,
     "Olivia has 3 x 25 = 75 stamps. Together they have 75 + 25 = 100.")
long("A theater sells adult tickets at 12 dollars and child tickets at 7 dollars. A group buys 3 adult tickets and 5 child tickets. How much do they pay?", 71, 3 * 12 + 5 * 7,
     "The adult tickets cost 3 x 12 = 36 dollars and the child tickets cost 5 x 7 = 35 dollars. They pay 36 + 35 = 71.")
long("A machine fills 45 bottles per minute. It runs from 9:00 am to 9:20 am but stops for 4 minutes. How many bottles does it fill?", 720, (20 - 4) * 45,
     "It works 20 - 4 = 16 minutes. It fills 16 x 45 = 720 bottles.")
# --- long_combine (20) : faits + calcul + code
comb("Multiply the number of sides of a pentagon by the number of days in a week.", 35, 5 * 7,
     "A pentagon has 5 sides and a week has 7 days. 5 x 7 = 35.")
comb("Add the atomic number of hydrogen to the atomic number of helium, then multiply by 10.", 30, (1 + 2) * 10,
     "Hydrogen has atomic number 1 and helium has atomic number 2. 1 + 2 = 3, and 3 x 10 = 30.")
comb("Take the number printed by this Python code and multiply it by 3: print(len('banana'))", 18, len("banana") * 3,
     "len('banana') is 6, so the code prints 6. Then 6 x 3 = 18.")
comb("How many years passed between the fall of the Berlin Wall and the year 2000?", 11, 2000 - 1989,
     "The Berlin Wall fell in 1989. 2000 - 1989 = 11.")
comb("Add the number of letters in the name of the capital of Germany to the number of legs of an insect.", 12, len("Berlin") + 6,
     "The capital of Germany is Berlin, which has 6 letters. An insect has 6 legs. 6 + 6 = 12.")
comb("Let n be the number printed by this Python code: print(sum([3, 5, 7])). What is n times 4?", 60, sum([3, 5, 7]) * 4,
     "The code prints 3 + 5 + 7 = 15. Then 15 x 4 = 60.")
comb("How many legs do 4 cats and 3 chickens have together?", 22, 4 * 4 + 3 * 2,
     "The cats have 4 x 4 = 16 legs and the chickens have 3 x 2 = 6 legs. 16 + 6 = 22.")
comb("Multiply the number of planets in our solar system by the number of sides of a square.", 32, 8 * 4,
     "There are 8 planets and a square has 4 sides. 8 x 4 = 32.")
comb("Divide the number of minutes in an hour by the number of sides of a triangle.", 20, 60 // 3,
     "An hour has 60 minutes and a triangle has 3 sides. 60 / 3 = 20.")
comb("Take the number printed by this Python code and subtract 5: print(3 * 4 + 1)", 8, 3 * 4 + 1 - 5,
     "The code prints 3 x 4 + 1 = 13. Then 13 - 5 = 8.")
comb("Add the number of days in 3 weeks to the number of months in a year.", 33, 3 * 7 + 12,
     "3 weeks have 3 x 7 = 21 days and a year has 12 months. 21 + 12 = 33.")
comb("Multiply the number of letters in the name of the capital of Egypt by the number of strings on a standard violin.", 20, len("Cairo") * 4,
     "The capital of Egypt is Cairo, which has 5 letters. A violin has 4 strings. 5 x 4 = 20.")
comb("Subtract the freezing point of water in degrees Fahrenheit from the number of degrees in a right angle.", 58, 90 - 32,
     "A right angle has 90 degrees and water freezes at 32 degrees Fahrenheit. 90 - 32 = 58.")
comb("Let n be the number printed by this Python code: print(len([4, 8, 15, 16, 23, 42])). What is n cubed?", 216, len([4, 8, 15, 16, 23, 42]) ** 3,
     "The list has 6 items, so the code prints 6. Then 6 x 6 = 36 and 36 x 6 = 216.")
comb("How many years passed between the United States Declaration of Independence and the year 1800?", 24, 1800 - 1776,
     "The Declaration of Independence was signed in 1776. 1800 - 1776 = 24.")
comb("How many wheels do 3 cars and 4 bicycles have together?", 20, 3 * 4 + 4 * 2,
     "The cars have 3 x 4 = 12 wheels and the bicycles have 4 x 2 = 8 wheels. 12 + 8 = 20.")
comb("Multiply the number of players a soccer team has on the field by the number of teams in a match.", 22, 11 * 2,
     "A soccer team has 11 players on the field and a match has 2 teams. 11 x 2 = 22.")
comb("Take the number printed by this Python code and add the number of continents: print(10 // 4)", 9, 10 // 4 + 7,
     "10 // 4 is 2, so the code prints 2. There are 7 continents. 2 + 7 = 9.")
comb("Multiply the number of sides of an octagon by the number of sides of a hexagon.", 48, 8 * 6,
     "An octagon has 8 sides and a hexagon has 6 sides. 8 x 6 = 48.")
comb("How many seconds are there in as many minutes as there are days in a week?", 420, 7 * 60,
     "A week has 7 days, so we need 7 minutes. 7 x 60 = 420.")

assert len(C) == 60 and len({c["question"] for c in C}) == 60
assert all(c["etapes"] and c["etapes"][-1] == c["reponses"][0] for c in C), "derniere etape = reponse"
anciens = set()
for f in ("cas_20.jsonl", "cas_100.jsonl"):
    anciens |= {json.loads(l)["question"] for l in (ICI / f).read_text(encoding="utf-8").splitlines()}
assert not anciens & {c["question"] for c in C}, "question deja dans cas_20 ou cas_100"
sortie = ICI / "cas_longs60.jsonl"
assert not sortie.exists(), "jeu deja ecrit : il est fige, ne pas l'ecraser"
sortie.write_text("\n".join(json.dumps(c) for c in C) + "\n", encoding="utf-8")
print("60 cas ecrits :", {f: sum(c["famille"] == f for c in C) for f in dict.fromkeys(c["famille"] for c in C)})
