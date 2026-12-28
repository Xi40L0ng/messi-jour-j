"""Récupère chez ESPN le point de tir et d'arrivée des buts de Messi absents de StatsBomb.

    python outils/espn.py    # écrit outils/espn.json
"""
import datetime as dt, json, re, sys, time, unicodedata, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
LIGUES = [("Ligue des champions", ["uefa.champions"]), ("La Liga", ["esp.1"]), ("Coupe du Roi", ["esp.copa_del_rey"]),
          ("Supercoupe d'Espagne", ["esp.super_cup"]), ("Supercoupe d'Europe", ["uefa.super_cup"]), ("Coupe du monde des clubs", ["fifa.cwc", "fifa.club.world.cup"]),
          ("Coupe du monde", ["fifa.world"]), ("Qualif. Coupe du monde", ["fifa.worldq.conmebol", "fifa.worldq"]), ("Copa América", ["conmebol.america"]),
          ("Match amical", ["fifa.friendly"]), ("Leagues Cup", ["concacaf.leagues.cup"]), ("Concacaf", ["concacaf.champions", "concacaf.champions_cup"]),
          ("Campeones", ["campeones.cup"]), ("Playoffs MLS", ["usa.1"]), ("MLS", ["usa.1"]), ("Ligue 1", ["fra.1"]), ("Trophée", ["fra.super_cup"])]
EQUIPE = {"Barça": "barcelona", "PSG": "paris", "Inter Miami": "miami", "Argentine": "argentina"}


def lit(url):
    for essai in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "messi-jour-j (projet perso)"}), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
        except OSError:
            pass
        time.sleep(1.5 * (essai + 1))
    return None


def norm(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def ligues(comp):
    # « Coupe du monde des clubs » passe avant « Coupe du monde »
    return next((l for n, l in sorted(LIGUES, key=lambda x: -len(x[0])) if comp.startswith(n)), [])


def match(m):
    date, eq, comp = m[0], EQUIPE[m[1]], m[5]
    j = dt.date.fromisoformat(date)
    for lg in ligues(comp):
        for k in (0, 1, -1):
            d = (j + dt.timedelta(k)).strftime("%Y%m%d")
            s = lit(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/scoreboard?dates={d}&limit=300")
            for e in (s or {}).get("events", []):
                if eq in norm(e.get("name")):
                    p = lit(f"https://sports.core.api.espn.com/v2/sports/soccer/leagues/{lg}/events/{e['id']}/competitions/{e['id']}/plays?limit=1000")
                    buts = [{"min": x["clock"].get("displayValue"), "per": x["period"]["number"], "type": x["type"]["type"], "txt": x.get("text"),
                             "a": [x.get("fieldPositionX"), x.get("fieldPositionY")], "b": [x.get("fieldPosition2X"), x.get("fieldPosition2Y"), x.get("fieldPosition2Z")],
                             "g": [x.get("goalPositionX"), x.get("goalPositionY"), x.get("goalPositionZ")]}
                            for x in (p or {}).get("items", []) if x.get("scoringPlay") and not x.get("shootout") and "messi" in norm(re.split(r"Assisted by", x.get("text") or x.get("shortText") or "")[0])]
                    return date, {"id": e["id"], "ligue": lg, "nom": e.get("name"), "n": (p or {}).get("count", 0), "buts": buts}
    return date, None


def main():
    M = [json.loads(l.rstrip(",")) for l in (RACINE / "buts.js").read_text(encoding="utf-8").split("\n") if l.startswith('["')]
    connus = json.loads((RACINE / "liste3d.js").read_text(encoding="utf-8").split("L3=")[1].rstrip(";\n"))
    todo = [m for m in M if m[0] not in connus]
    # étalonnage : un match connu sur quatre depuis 2012
    todo += [m for m in M if m[0] in connus and m[0] > "2012"][::4]
    with ThreadPoolExecutor(4) as ex:
        res = {}
        for i, (d, r) in enumerate(ex.map(match, todo), 1):
            res[d] = r
            if i % 25 == 0:
                print(i, "/", len(todo), flush=True)
    (RACINE / "outils" / "espn.json").write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding="utf-8")
    print("matchs trouvés", sum(bool(r) for r in res.values()), "buts", sum(len(r["buts"]) for r in res.values() if r))


if __name__ == "__main__":
    main()
