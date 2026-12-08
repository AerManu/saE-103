from decimal import Decimal, ROUND_HALF_UP

TAUX = {
    "normal": Decimal("20"),
    "intermediaire": Decimal("10"),
    "reduit": Decimal("5.5"),
    "super_reduit": Decimal("2.1"),
}


def arrondir(montant):
    """Arrondit un montant au centime (0,005 -> 0,01)."""
    return montant.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculer_ht(ttc, taux):
    """HT = TTC / (1 + taux/100). Ex : 12,00 à 20 % -> 10,00."""
    diviseur = 1 + taux / 100
    return arrondir(ttc / diviseur)


def calculer_tva(ttc, ht):
    """TVA = TTC - HT : par soustraction pour que HT + TVA = TTC pile."""
    return arrondir(ttc - ht)


if __name__ == "__main__":
    tests = [
        (Decimal("12.00"), TAUX["normal"]),
        (Decimal("12.50"), TAUX["normal"]),
        (Decimal("5.49"), TAUX["reduit"]),
    ]
    for ttc, taux in tests:
        ht = calculer_ht(ttc, taux)
        tva = calculer_tva(ttc, ht)
        print(f"TTC {ttc} à {taux} % -> HT {ht} / TVA {tva}")


