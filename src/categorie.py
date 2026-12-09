from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB

from collections.abc import Iterable

MOTS_CLES = {
    "carburant": ["gazole", "gasoil", "sp95", "sp98", "e10", "e85", "carburant", "station", "esso", "shell", "avia", "bp ", "litres", "pompe"],
    "restaurant": ["restaurant", "brasserie", "menu", "plat du jour", "dessert", "boisson", "cafe", "café", "pizzeria", "kebab", "mcdonald", "burger king", "kfc", "couvert", "pourboire", "table"],
    "alimentation": ["boulangerie", "baguette", "pain", "croissant", "carrefour", "leclerc", "auchan", "intermarche", "lidl", "aldi", "monoprix", "fruits", "legumes", "lait", "eau minerale", "epicerie"],
    "fournitures": ["bureau vallee", "ramette", "papier a4", "stylo", "classeur", "cartouche", "toner", "agrafeuse", "enveloppe", "post-it", "surligneur", "cahier", "chemise cartonnee"],
    "informatique": ["fnac", "darty", "boulanger", "ldlc", "cle usb", "souris", "clavier", "ecran", "cable hdmi", "disque dur", "chargeur", "logiciel", "licence", "imprimante"],
    "transport": ["sncf", "tgv", "ter", "ouigo", "billet", "peage", "autoroute", "aprr", "vinci", "parking", "taxi", "uber", "tcl", "ticket de bus", "navigo"],
    "hebergement": ["hotel", "hôtel", "ibis", "nuitee", "chambre", "taxe de sejour", "petit dejeuner", "airbnb", "check-in"],
    "pharmacie": ["pharmacie", "parapharmacie", "medicament", "doliprane", "ordonnance", "pansement", "gel hydroalcoolique"],
}

TAUX_CATEGORIE = {
    "carburant": "normal",
    "restaurant": "intermediaire",
    "alimentation": "reduit",
    "fournitures": "normal",
    "informatique": "normal",
    "transport": "intermediaire",
    "hebergement": "intermediaire",
    "pharmacie": "super_reduit",
}

EXEMPLES = [
    ("esso station plein gazole 42 litres", "carburant"),
    ("total energies sp95 e10 pompe 3", "carburant"),
    ("avia carburant sp98 35,20 l", "carburant"),
    ("shell gasoil litres prix unitaire", "carburant"),
    ("intermarche station e85 pompe 5", "carburant"),
    ("brasserie du centre menu du jour cafe", "restaurant"),
    ("pizzeria margherita boisson dessert", "restaurant"),
    ("restaurant le lyonnais 2 couverts plat vin", "restaurant"),
    ("mcdonald menu best of coca", "restaurant"),
    ("kebab sandwich frites boisson", "restaurant"),
    ("boulangerie baguette croissant pain au chocolat", "alimentation"),
    ("carrefour market lait oeufs fromage", "alimentation"),
    ("leclerc eau minerale pack fruits legumes", "alimentation"),
    ("lidl cafe moulu sucre biscuits", "alimentation"),
    ("monoprix salade jambon yaourt", "alimentation"),
    ("bureau vallee ramette papier a4 stylos", "fournitures"),
    ("cartouche encre noire hp classeur", "fournitures"),
    ("agrafeuse enveloppes post-it surligneur", "fournitures"),
    ("toner laser brother cahier", "fournitures"),
    ("chemise cartonnee intercalaires stylo bille", "fournitures"),
    ("fnac cle usb 64 go souris sans fil", "informatique"),
    ("darty ecran 24 pouces cable hdmi", "informatique"),
    ("ldlc clavier disque dur externe", "informatique"),
    ("boulanger imprimante chargeur", "informatique"),
    ("licence logiciel antivirus 1 an", "informatique"),
    ("sncf billet tgv lyon paris", "transport"),
    ("peage autoroute aprr classe 1", "transport"),
    ("parking indigo 2h centre ville", "transport"),
    ("taxi course aeroport", "transport"),
    ("ter bourg en bresse lyon part dieu", "transport"),
    ("hotel ibis nuitee chambre double", "hebergement"),
    ("taxe de sejour petit dejeuner hotel", "hebergement"),
    ("chambre single 1 nuit check-in", "hebergement"),
    ("hotel du parc nuitee parking", "hebergement"),
    ("airbnb sejour 2 nuits menage", "hebergement"),
    ("pharmacie doliprane 1000 mg", "pharmacie"),
    ("parapharmacie gel hydroalcoolique pansements", "pharmacie"),
    ("pharmacie ordonnance medicament", "pharmacie"),
    ("pharmacie masques thermometre", "pharmacie"),
    ("medicament sirop toux pharmacie centrale", "pharmacie"),
    ("repas midi client entree plat", "restaurant"),
    ("dejeuner d'affaires 2 personnes", "restaurant")
]

def par_mot_cles(texte):
    txt = texte.lower()
    for categorie, mot in MOTS_CLES.items():
        for m in mot:
            if m in txt:
                return categorie
    return None

def entrainer_modele():
    textes = [t for t,c in EXEMPLES]
    etiquettes = [c for t,c in EXEMPLES]
    vec = TfidfVectorizer()
    X = vec.fit_transform(textes)
    modele = MultinomialNB().fit(X, etiquettes)
    return vec, modele


_MODELE = None   # entraîné une seule fois, au premier besoin (pas à chaque ticket)


def categoriser(texte):
    global _MODELE
    mc = par_mot_cles(texte)
    if mc is not None:
        return mc
    if _MODELE is None:
        _MODELE = entrainer_modele()
    vec, modele = _MODELE
    return modele.predict(vec.transform([texte]))[0]


if __name__ == "__main__":
    tests = [
        "PLEIN GAZOLE 40L",
        "chambre 1 nuit",
        "cahier et stylos",
        "boulangerie 2 croissants",
        "repas midi avec client",
    ]
    for t in tests:
        print(t, "->", categoriser(t))
