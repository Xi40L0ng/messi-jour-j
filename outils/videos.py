"""Cherche sur YouTube une vidéo pour chaque match de buts.js qui n'en a pas.

    pip install yt-dlp
    python outils/videos.py            # tous les matchs sans vidéo
    python outils/videos.py --max 20   # essai rapide

Une vidéo n'est retenue que si son titre cite l'adversaire et confirme le match
(date exacte, ou score + année/saison), et si YouTube autorise la lecture hors de son site.
Le détail des choix est écrit dans outils/videos-trouvees.csv pour relecture.
"""
import argparse, csv, json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
BUTS = RACINE / "buts.js"
JOURNAL = RACINE / "outils" / "videos-trouvees.csv"
REFUS = RACINE / "outils" / "videos-refusees.txt"
REFUSEES = {l.split()[0] for l in REFUS.read_text(encoding="utf-8").splitlines() if l.strip() and l[0] != "#"} if REFUS.exists() else set()
EQUIPE = {"Barça": "Barcelona", "Argentine": "Argentina"}
MOTS_EQUIPE = {"Barça": ["barcelona", "barca", "fcb"], "PSG": ["psg", "paris"],
               "Inter Miami": ["miami"], "Argentine": ["argentin"]}
# Mots trop vagues pour reconnaître un adversaire
VAGUES = {"real", "club", "city", "united", "sporting", "athletic", "atletico", "deportivo", "racing",
          "union", "new", "york", "san", "los", "angeles", "saint", "germain", "racing", "bayer", "inter",
          "arab", "emirates", "states", "fc", "cf", "sc", "ac", "rc", "ud", "de", "la", "as", "og", "and"}
ALIAS = {
    "Borussia Dortmund": ["dortmund", "bvb"], "Borussia Mönchengladbach": ["gladbach", "monchengladbach"],
    "Sporting Lisbon": ["sporting"], "New England Revolution": ["new england"], "Olympiacos": ["olympiac", "olympiak"],
    "Real Madrid": ["real madrid", "r madrid", "clasico"], "Real Sociedad": ["sociedad"], "Real Betis": ["betis"],
    "Real Mallorca": ["mallorca"], "Real Zaragoza": ["zaragoza"], "Real Valladolid": ["valladolid"],
    "Atlético Madrid": ["atletico madrid", "atletico de madrid", "atl madrid", "atleti", "atletico"],
    "Athletic Bilbao": ["bilbao", "athletic club", "athletic"], "Celta de Vigo": ["celta"],
    "Deportivo La Coruña": ["deportivo", "coruna", "depor"], "Sporting Gijón": ["gijon"],
    "Manchester City": ["manchester city", "man city"], "Manchester United": ["manchester united", "man utd", "man united"],
    "Paris Saint-Germain": ["psg", "paris"], "Bayern München": ["bayern"], "Bayer Leverkusen": ["leverkusen"],
    "AC Milan": ["milan"], "AS Roma": ["roma"], "PSV Eindhoven": ["psv"], "Racing Santander": ["santander", "racing"],
    "New York Red Bulls": ["red bull", "rbny"], "New York City FC": ["new york city", "nycfc"],
    "Los Angeles FC": ["lafc", "los angeles fc"], "Los Angeles Galaxy": ["galaxy"], "D.C. United": ["dc united", "d c united"],
    "Atlanta United FC": ["atlanta"], "Sporting Kansas City": ["kansas"], "San Diego FC": ["san diego"],
    "St. Louis City": ["louis"], "Philadelphia Union": ["philadelphia"], "Atlético San Luis": ["san luis"],
    "United States": ["usa", "united states", "estados unidos"], "United Arab Emirates": ["uae", "emirates", "emiratos"],
    "Saudi Arabia": ["saudi", "saudita"], "CA River Plate": ["river plate", "river"], "Netherlands": ["netherlands", "holland", "paises bajos"],
    "Bosnia-Herzegovina": ["bosnia"], "Brazil": ["brazil", "brasil"], "Croatia": ["croatia", "croacia"], "Mexico": ["mexico"],
    "Switzerland": ["switzerland", "suiza"], "Olympique Lyonnais": ["lyon"], "Lyon": ["lyon"], "FC Copenhagen": ["copenhag", "kobenhavn"],
    "Dynamo Kyiv": ["kyiv", "kiev"], "Clermont Foot 63": ["clermont"], "Club Brugge": ["brugge", "bruges"], "RB Leipzig": ["leipzig"],
    "Slavia Prague": ["slavia"], "Spartak Moscow": ["spartak"], "Cruz Azul": ["cruz azul"], "Las Palmas": ["palmas"],
    "Hong Kong": ["hong kong"], "Cape Verde": ["cape verde", "cabo verde"], "Spain": ["spain", "espana"], "Germany": ["germany", "alemania"],
}
REJET = re.compile(r"\b(fifa ?[012]\d|fc ?2[4-9]|pes ?\d*|e ?football|gameplay|ps[345]|xbox|simulation|reaction|reacts?|reaccion|"
                   r"preview|prediction|predicted|lineups?|podcast|press conference|rueda de prensa|interview|women|femen\w*|femin\w*|"
                   r"u ?(?:17|19|20|23)|legends|trailer|full match|partido completo|live stream|en vivo|lego|animation|minecraft|442oons|cartoon|parod\w*|vlog\w*|gamedayvlog|stands|tribun\w*|camp nou view|stats|miss|missed|skills?|audio|cadena ser|promo|dls|recreated|photos|fan view|autograph)\b")
MOIS = "january february march april may june july august september october november december".split()


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return t


def mots(t):
    return " " + re.sub(r"[^a-z0-9]+", " ", norm(t)).strip() + " "


def noms(adv):
    if adv in ALIAS:
        return ALIAS[adv]
    m = [x for x in mots(adv).split() if len(x) > 3 and x not in VAGUES]
    return m or [mots(adv).strip()]


def dates_du_titre(t):
    """Dates complètes du titre, dans les deux lectures jour/mois et mois/jour."""
    s = set()
    for a, b, c in re.findall(r"\b(\d{1,4})[-/.](\d{1,2})[-/.](\d{2,4})\b", t):
        if len(a) == 4:
            s.add((int(a), int(b), int(c)))
        elif len(a) <= 2:
            y = int(c) + (2000 if len(c) == 2 else 0)
            s |= {(y, int(b), int(a)), (y, int(a), int(b))}
    for i, m in enumerate(MOIS, 1):
        for d, y in re.findall(rf"\b(\d{{1,2}})(?:st|nd|rd|th)? {m[:3]}[a-z]*\.?,? (\d{{4}})", t):
            s.add((int(y), i, int(d)))
        for d, y in re.findall(rf"\b{m[:3]}[a-z]*\.? (\d{{1,2}})(?:st|nd|rd|th)?,? (\d{{4}})", t):
            s.add((int(y), i, int(d)))
    return s


def note(match, v):
    """Note d'une vidéo pour un match ; None si elle ne convient pas."""
    date, eq, _, score = match[:4]
    adv = match[7]
    y, m, d = map(int, date.split("-"))
    t, w = norm(v.get("title")), mots(v.get("title"))
    if v.get("id") in REFUSEES or REJET.search(w + mots(v.get("channel")).replace("skills", "")) or not any(" " + n in w for n in noms(adv)):
        return None
    messi = " messi" in w
    if not messi and not any(" " + n in w for n in MOTS_EQUIPE[eq]):
        return None
    dur = v.get("duration") or 0
    if dur and not 6 <= dur <= 1500:
        return None
    dt = dates_du_titre(t)
    exact = any(yy == y and mm == m and abs(dd - d) <= 1 for yy, mm, dd in dt)
    if dt and not exact:
        return None
    # saison « 2012/13 », « 12-13 », « 2012-2013 »
    deb = y if m >= 7 else y - 1
    sans = re.sub(r"\b\d{1,4}[-/.]\d{1,2}[-/.]\d{2,4}\b", " ", t)
    saisons = {(int(a) % 100, int(b) % 100) for a, b in re.findall(r"\b((?:20)?\d{2}) ?[-/] ?((?:20)?\d{2})\b", sans)
               if (int(a) + 1) % 100 == int(b) % 100 and int(a) % 100 >= 4}
    sais = (deb % 100, (deb + 1) % 100) in saisons
    if saisons and not sais:
        return None
    ans = {int(a) for a in re.findall(r"\b(20[012]\d)\b", sans)}
    an = y in ans
    if ans and not an and not sais and not exact:
        return None
    a, b = score.split("-")
    sc = {(p, q) for p, q in re.findall(r"(?<![\d/.-])(\d{1,2}) ?[-:–] ?(\d{1,2})(?![\d/.-])", sans)
          if int(p) < 13 and int(q) < 13}
    bon = (a, b) in sc or (b, a) in sc
    # Un autre score peut être celui du moment du but : on l'accepte seulement avec la date exacte
    if sc and not bon and not exact:
        return None
    if not (exact or (bon and (an or sais))):
        return None
    n = 6 * exact + 4 * bon + 2 * an + 2 * sais + 3 * messi + (1 if re.search(r"\bgo(al|l)", t) else 0)
    if dur:
        n += 2 if dur <= 240 else 1 if dur <= 720 else 0
    return n


def lisible_ailleurs(vid):
    """True si YouTube autorise l'intégration, False si refusé ou supprimé."""
    u = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}", safe="")
    for essai in range(3):
        try:
            with urllib.request.urlopen(u, timeout=15):
                return True
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404):
                return False
        except OSError:
            pass
        time.sleep(2 * (essai + 1))
    return False


def recherche(q, n=12):
    import yt_dlp
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True}) as y:
        return [e for e in y.extract_info(f"ytsearch{n}:{q}", download=False).get("entries") or [] if e]


def requetes(m):
    eq, adv, an = EQUIPE.get(m[1], m[1]), m[7], m[0][:4]
    return [f"Messi goal {eq} vs {adv} {m[3]} {an}", f"{eq} {adv} {m[3]} {an} highlights goals",
            f"Messi vs {adv} {'-'.join(reversed(m[0].split('-')))}"]


def cherche(m, chercher=recherche, verif=lisible_ailleurs):
    vus, erreurs = {}, 0
    for q in requetes(m):
        try:
            for v in chercher(q):
                n = note(m, v)
                if n is not None:
                    vus[v["id"]] = max((n, v), vus.get(v["id"], (-1, v)), key=lambda x: x[0])
        except Exception as e:  # réseau, blocage YouTube
            erreurs += 1
            print("  erreur :", str(e)[:140], file=sys.stderr)
        for n, v in sorted(vus.values(), key=lambda x: -x[0])[:5]:
            if not v.get("ok_vu"):
                v["ok_vu"] = True
                if verif(v["id"]):
                    return n, v, erreurs
    return None, None, erreurs


OFFICIELS = re.compile(r"laliga|ligue 1|fifa$|bein sports|uefa$", re.I)  # chaînes qui bloquent toujours la lecture ailleurs


def candidates(m, chercher=recherche, verif=lisible_ailleurs, nb=8):
    """Jusqu'à nb vidéos de rechange pour un match, de la plus sûre à la moins sûre."""
    deja = {v[1] for v in m[8]}
    vus = {}
    eq, adv, an = EQUIPE.get(m[1], m[1]), m[7], m[0][:4]
    jma = "/".join(reversed(m[0].split("-")))
    for q in requetes(m) + [f"Messi gol {adv} {jma}", f"{eq} vs {adv} {jma} all goals", f"{eq} {adv} {m[3]} {an} resumen goles"]:
        try:
            for v in chercher(q, 20):
                n = note(m, v)
                if n is not None and v["id"] not in deja and not OFFICIELS.search(v.get("channel") or ""):
                    vus[v["id"]] = (n, v)
        except Exception as e:
            print("  erreur :", str(e)[:140], file=sys.stderr)
    ok = []
    for n, v in sorted(vus.values(), key=lambda x: -x[0]):
        if verif(v["id"]):
            ok.append([v["id"], v["title"], v.get("channel") or "", n])
        if len(ok) >= nb:
            break
    return ok


def mode_candidates(fils):
    _, matchs = lire()
    retest = set(json.loads((RACINE / "outils" / "a-retester.json").read_text()))
    todo = [m for m in matchs.values() if not m[8] or all(len(v) > 3 or v[1] in retest for v in m[8])]
    print(len(todo), "matchs à compléter", flush=True)
    with ThreadPoolExecutor(fils) as ex:
        res = {}
        for k, (m, c) in enumerate(zip(todo, ex.map(candidates, todo)), 1):
            res[m[0]] = c
            if k % 25 == 0:
                print(k, flush=True)
    lignes = ",\n".join(f"{json.dumps(d)}:{json.dumps(c, ensure_ascii=False)}" for d, c in res.items())
    (RACINE / "outils" / "candidates.js").write_text(
        "// vidéos de rechange à essayer dans test-lecture.html\nconst RETEST=" + json.dumps(sorted(retest)) + ";\nconst C={\n" + lignes + "\n};\n", encoding="utf-8")
    print("Terminé :", sum(bool(c) for c in res.values()), "matchs avec au moins une vidéo de rechange,", sum(map(len, res.values())), "vidéos")


def lire():
    lignes = BUTS.read_text(encoding="utf-8").split("\n")
    return lignes, {i: json.loads(l.rstrip(",")) for i, l in enumerate(lignes) if l.startswith('["')}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--max", type=int, default=0)
    p.add_argument("--fils", type=int, default=4)
    p.add_argument("--candidates", action="store_true", help="chercher des vidéos de rechange")
    a = p.parse_args()
    if a.candidates:
        return mode_candidates(a.fils)
    lignes, matchs = lire()
    todo = [i for i, m in matchs.items() if not m[8]]
    todo = todo[: a.max] if a.max else todo
    print(len(todo), "matchs sans vidéo")
    trouves, rates, journal = 0, 0, []

    def un(i):
        r = cherche(matchs[i])
        time.sleep(0.5)
        return i, r

    with ThreadPoolExecutor(a.fils) as ex:
        for k, (i, (n, v, err)) in enumerate(ex.map(un, todo), 1):
            m = matchs[i]
            if v:
                trouves += 1
                m[8] = [[[x.rstrip("pc") for x in m[6]], v["id"], "r"]]
                virgule = "," if lignes[i].endswith(",") else ""
                lignes[i] = json.dumps(m, ensure_ascii=False, separators=(",", ":")) + virgule
            rates += err >= 3
            journal.append([m[0], m[1], m[7], m[3], n or "", v["id"] if v else "", v["title"] if v else "",
                            (v.get("channel") or "") if v else "", (v.get("duration") or "") if v else ""])
            if k % 20 == 0:
                print(f"{k}/{len(todo)} : {trouves} trouvées", flush=True)
            if k == 20 and rates >= 18:
                sys.exit("YouTube bloque les recherches depuis cette machine. Relance le script depuis ton ordinateur.")
    BUTS.write_text("\n".join(lignes), encoding="utf-8")
    if JOURNAL.exists():
        nouveaux = {j[0] for j in journal}
        with JOURNAL.open(encoding="utf-8") as f:
            anciens = [l for l in list(csv.reader(f))[1:] if l and l[0] not in nouveaux]
        journal = sorted(anciens + journal, key=lambda j: j[0])
    with JOURNAL.open("w", newline="", encoding="utf-8") as f:
        c = csv.writer(f)
        c.writerow(["date", "equipe", "adversaire", "score", "note", "video", "titre", "chaine", "duree"])
        c.writerows(journal)
    print(f"Terminé : {trouves} vidéos trouvées, {len(todo) - trouves} matchs restent en recherche YouTube.")


if __name__ == "__main__":
    main()
