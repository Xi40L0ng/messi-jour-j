"""Relève l'adresse des bandes d'aperçu YouTube (rien n'est téléchargé). Usage : python outils/apercus.py ID ID …"""
import json, sys
import yt_dlp

res = {}
for i in [a for a in sys.argv[1:] if a != "--"]:
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "ignore_no_formats_error": True}) as y:
            v = y.extract_info(f"https://www.youtube.com/watch?v={i}", download=False)
        res[i] = {"duree": v.get("duration"), "titre": v.get("title"), "sb": [
            {"l": f.get("width"), "h": f.get("height"), "c": f.get("columns"), "r": f.get("rows"), "fps": f.get("fps"), "u": [x["url"] for x in f.get("fragments") or []]}
            for f in v.get("formats") or [] if f.get("format_note") == "storyboard"]}
    except Exception as e:
        res[i] = {"erreur": str(e)[:160]}
json.dump(res, open("outils/apercus.json", "w"), indent=0)
print(sum(bool(r.get("sb")) for r in res.values()), "/", len(res))
print(next((r["erreur"] for r in res.values() if r.get("erreur")), ""))
