

from flask import Flask, render_template, request, jsonify
from inference_engine import preporaci
from knowledge_base import META_ZNAEENJE

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/preporaci", methods=["POST"])
def dobij_preporaci():
    """API endpoint — прима JSON профил, враќа препораки."""
    data = request.get_json()

    # Мапирање на frontend вредности кон интерни
    prioriteti_map = {
        "romantika": "romantika",
        "avantura": "avantura",
        "kultura": "kultura",
        "relaksacija": "relaksacija",
        "priroda": "priroda",
        "gastro": "gastro",
        "semejstvo": "semejstvo",
    }

    korisnik_profil = {
        "prioriteti": [prioriteti_map.get(p, p) for p in data.get("prioriteti", [])],
        "klima": data.get("klima", "mediteranska"),
        "budzet": data.get("budzet", "sreden"),
        "guzva_pref": data.get("guzva_pref", "sredno"),
        "tip_pref": data.get("tip_pref", "bilo_koj"),
        "kontinent_pref": data.get("kontinent_pref", "bilo_koj"),
    }

    rezultati = preporaci(korisnik_profil, top_n=5)

    # Форматирај за JSON
    odgovor = []
    for r in rezultati:
        f = r["fakti"]
        odgovor.append({
            "ime": r["ime_prikaz"],
            "zemja": f.get("zemja", ""),
            "kontinent": f.get("kontinent", ""),
            "klima": f.get("klima", ""),
            "tip": f.get("tip", ""),
            "budzet": f.get("budzet", ""),
            "budzet_opis": META_ZNAEENJE["budzet_opis"].get(f.get("budzet", ""), ""),
            "guzva": f.get("guzva", ""),
            "opis": f.get("opis", ""),
            "najdobro_za": f.get("najdobro_za", []),
            "scores": {
                "romantika": f.get("romantika", 0),
                "kultura": f.get("kultura", 0),
                "avantura": f.get("avantura", 0),
                "relaksacija": f.get("relaksacija", 0),
                "priroda": f.get("priroda", 0),
                "gastro": f.get("gastro", 0),
                "semejstvo": f.get("semejstvo", 0),
            },
            "knn_skor": r["knn_skor"],
            "pravila_count": len(r["aktivirani_pravila"]),
            "aktivirani_pravila": [p["opis"] for p in r["aktivirani_pravila"]],
            "finalen_skor": r["finalen_skor"],
            "objasnenije": r["objasnenije"],
        })

    return jsonify({"rezultati": odgovor, "profil": korisnik_profil})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
