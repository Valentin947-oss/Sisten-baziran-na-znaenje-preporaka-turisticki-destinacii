
import math
from knowledge_base import FAKTI_DESTINACII, PRAVILA, META_ZNAEENJE

#  ПОМОШНИ ФУНКЦИИ

BUDZET_NIVO = {"evtin": 1, "sreden": 2, "visok": 3, "mnogu_visok": 4}
GUZVA_NIVO  = {"niska": 1, "sredno": 2, "visoka": 3, "mnogu_visoka": 4}

def budzet_kompatibilen(korisnik_budzet, dest_budzet):
    """Враќа True ако буџетот е компатибилен."""
    k = BUDZET_NIVO.get(korisnik_budzet, 2)
    d = BUDZET_NIVO.get(dest_budzet, 2)
    return d <= k + 1  # дозволи едно ниво над

def guzva_kompatibilna(korisnik_guzva_pref, dest_guzva):
    """Враќа True ако гужвата одговара на преференцијата."""
    if korisnik_guzva_pref == "niska":
        return GUZVA_NIVO.get(dest_guzva, 2) <= 2
    elif korisnik_guzva_pref == "sredno":
        return GUZVA_NIVO.get(dest_guzva, 2) <= 3
    return True  # прифаќа сè

#  ПРИМЕНА НА ПРАВИЛА

def primeni_pravila(dest_fakti, korisnik_profil):
    """
    Forward chaining — применува сите правила врз дестинацијата.
    Враќа: (вкупен бонус, листа на активирани правила со објаснување)
    """
    aktivirani = []
    vkupen_bonus = 0

    for pravilo in PRAVILA:
        uslovi = pravilo["uslovi"]
        zadovolen = True
        objasnenija = []

        # Провери минимални вредности за атрибути
        for attr in ["romantika", "avantura", "kultura", "gastro",
                     "relaksacija", "semejstvo", "priroda"]:
            min_key = f"{attr}_min"
            if min_key in uslovi:
                if dest_fakti.get(attr, 0) < uslovi[min_key]:
                    zadovolen = False
                    break
                objasnenija.append(f"{attr}={dest_fakti[attr]}/10")

        if not zadovolen:
            continue

        # Провери клима
        if "klima" in uslovi:
            if dest_fakti.get("klima") not in uslovi["klima"]:
                zadovolen = False

        # Провери тип
        if "tip" in uslovi:
            if dest_fakti.get("tip") not in uslovi["tip"]:
                zadovolen = False

        # Провери тип_не (исклучи типови)
        if "tip_ne" in uslovi:
            if dest_fakti.get("tip") in uslovi["tip_ne"]:
                zadovolen = False

        # Провери буџет
        if "budzet" in uslovi:
            if dest_fakti.get("budzet") not in uslovi["budzet"]:
                zadovolen = False

        # Провери гужва
        if "guzva" in uslovi:
            if dest_fakti.get("guzva") not in uslovi["guzva"]:
                zadovolen = False

        # Провери гужва_не
        if "guzva_ne" in uslovi:
            if dest_fakti.get("guzva") in uslovi["guzva_ne"]:
                zadovolen = False

        if zadovolen:
            bonus = pravilo["zakljucok"]["bonus"]
            vkupen_bonus += bonus
            aktivirani.append({
                "id": pravilo["id"],
                "opis": pravilo["opis"],
                "tip": pravilo["zakljucok"]["preporaka_tip"],
                "bonus": bonus,
            })

    return vkupen_bonus, aktivirani

#  kNN ПРЕСМЕТУВАЊЕ (Python)

def knn_skor(dest_fakti, korisnik_profil):
    """
    Пресметува kNN скор — Евклидова оддалеченост во 7D простор.
    Помала оддалеченост = поголем скор.
    """
    atributi = ["priroda", "kultura", "avantura", "relaksacija",
                "romantika", "semejstvo", "gastro"]

    # Кориснички вектор: 10 за приоритетни, 5 за останатите
    prioriteti = korisnik_profil.get("prioriteti", [])
    k_vec = []
    for a in atributi:
        if a in prioriteti:
            k_vec.append(10.0)
        elif len(prioriteti) > 0:
            k_vec.append(4.0)
        else:
            k_vec.append(5.0)

    d_vec = [float(dest_fakti.get(a, 5)) for a in atributi]

    # Евклидова оддалеченост
    rastojanie = math.sqrt(sum((k - d) ** 2 for k, d in zip(k_vec, d_vec)))

    # Нормализирај: макс можна оддалеченост е sqrt(7 * 81) ≈ 23.8
    max_rast = math.sqrt(7 * 81)
    skor = (1 - rastojanie / max_rast) * 100

    return round(skor, 2)

#  ГЛАВНА ФУНКЦИЈА — INFERENCE

def preporaci(korisnik_profil, top_n=5):
    """
    Главна функција на Inference Engine.

    Параметри:
        korisnik_profil: {
            "prioriteti": ["romantika", "gastro"],   # атрибути
            "klima": "mediteranska",
            "budzet": "sreden",
            "guzva_pref": "sredno",
            "tip_pref": "grad",                      # None = сè
            "kontinent_pref": None,                  # None = сè
        }

    Враќа: листа на {dest, skor, pravila, objasnenije}
    """
    rezultati = []

    for ime, fakti in FAKTI_DESTINACII.items():

        # ── ХАРД ФИЛТРИ (апсолутни правила) ──
        if not budzet_kompatibilen(korisnik_profil.get("budzet", "sreden"),
                                    fakti.get("budzet", "sreden")):
            continue

        if not guzva_kompatibilna(korisnik_profil.get("guzva_pref", "sredno"),
                                   fakti.get("guzva", "sredno")):
            continue

        if (korisnik_profil.get("kontinent_pref") and
                korisnik_profil["kontinent_pref"] != "bilo_koj" and
                fakti.get("kontinent") != korisnik_profil["kontinent_pref"]):
            continue

        if (korisnik_profil.get("tip_pref") and
                korisnik_profil["tip_pref"] != "bilo_koj" and
                fakti.get("tip") != korisnik_profil["tip_pref"]):
            continue

        # ── INFERENCE: примени правила ──
        pravila_bonus, aktivirani_pravila = primeni_pravila(fakti, korisnik_profil)

        # ── kNN СКОР ──
        knn = knn_skor(fakti, korisnik_profil)

        # ── КЛИМА БОНУС ──
        klima_bonus = 8 if fakti.get("klima") == korisnik_profil.get("klima") else 0

        # ── ФИНАЛЕН СКОР ──
        # 50% kNN + 30% правила + 20% клима
        finalen = round((knn * 0.5) + (min(pravila_bonus, 60) * 0.3) + (klima_bonus * 0.2 * 10), 2)

        # ── ГЕНЕРИРАЈ ОБЈАСНУВАЊЕ (зошто оваа дестинација?) ──
        objasnenije = generuj_objasnenije(fakti, aktivirani_pravila,
                                          korisnik_profil, knn, klima_bonus)

        rezultati.append({
            "ime": ime,
            "ime_prikaz": ime.replace("_", " "),
            "fakti": fakti,
            "knn_skor": knn,
            "pravila_bonus": pravila_bonus,
            "aktivirani_pravila": aktivirani_pravila,
            "klima_bonus": klima_bonus,
            "finalen_skor": finalen,
            "objasnenije": objasnenije,
        })

    # Рангирај по финален скор
    rezultati.sort(key=lambda x: x["finalen_skor"], reverse=True)
    return rezultati[:top_n]

    #OБJАСНУВАЊЕ

def generuj_objasnenije(fakti, aktivirani_pravila, profil, knn, klima_bonus):
    """
    Генерира текстуално објаснување ЗОШТО е препорачана дестинацијата.
    Ова е клучен дел на KBS — transparency / explainability.
    """
    delovi = []

    # Објасни кои правила се активирани
    if aktivirani_pravila:
        tipovi = list(set(p["tip"].replace("_", " ") for p in aktivirani_pravila))
        delovi.append(f"Активирани {len(aktivirani_pravila)} правила: {', '.join(tipovi[:3])}")

    # Објасни kNN сличност
    if knn >= 75:
        delovi.append("Многу блиску до твојот профил (kNN ≥ 75%)")
    elif knn >= 55:
        delovi.append("Добро совпаѓање со твоите преференции")

    # Објасни клима
    if klima_bonus > 0:
        klima_info = META_ZNAEENJE["klimi"].get(fakti.get("klima", ""), [""])[0]
        delovi.append(f"Климата е: {klima_info}")

    # Objasni топ атрибути на дестинацијата
    attrs = ["romantika", "kultura", "avantura", "relaksacija", "priroda", "gastro", "semejstvo"]
    labels = {
        "romantika": "Романтика", "kultura": "Култура", "avantura": "Авантура",
        "relaksacija": "Опуштање", "priroda": "Природа",
        "gastro": "Гастрономија", "semejstvo": "Семејство"
    }
    top3 = sorted(attrs, key=lambda a: fakti.get(a, 0), reverse=True)[:3]
    top_str = ", ".join(f"{labels[a]} {fakti[a]}/10" for a in top3)
    delovi.append(f"Силни страни: {top_str}")

    return " · ".join(delovi)
