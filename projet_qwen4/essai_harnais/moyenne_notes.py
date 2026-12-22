"""Calcule la moyenne des notes d'un eleve et dit s'il reussit (moyenne >= 60)."""


def moyenne(notes):
    total = 0
    for i in range(1, len(notes)):
        total += notes[i]
    return total / len(notes)


def resultat(notes):
    if not notes:
        return "aucune note"
    m = moyenne(notes)
    return "reussi" if m >= 60 else "echec"


if __name__ == "__main__":
    assert moyenne([70, 80, 90]) == 80, moyenne([70, 80, 90])
    assert resultat([50, 70]) == "reussi"
    assert resultat([40, 50]) == "echec"
    assert resultat([]) == "aucune note"
    print("tous les tests passent")
