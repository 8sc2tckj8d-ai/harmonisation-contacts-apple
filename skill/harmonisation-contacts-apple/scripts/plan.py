#!/usr/bin/env python3
"""plan.py <carnet.json> <regles.json> <dossier de travail> : propose les modifications et crée un aperçu local."""
import collections, html, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *

PARTICULES = {"de", "du", "des", "la", "le", "les", "van", "von", "der", "den", "ten", "ter", "da", "di", "dos", "del", "et"}
# Préfixes français à ne pas convertir en +33 : outre-mer (indicatifs propres) et numéros spéciaux
FR_A_REVOIR = ("0262", "0263", "0269", "0590", "0594", "0596", "0639", "0690", "0691", "0692", "0693", "0694", "0696", "0697", "08")
PAYS = {"FR": ("33", (10,), (1, 2, 2, 2, 2)), "CH": ("41", (10,), (2, 3, 2, 2)), "BE": ("32", (9, 10), None)}

def casse(s):
    """Corrige seulement ce qui est entièrement en majuscules ou en minuscules ; le reste est jugé volontaire."""
    if len([x for x in s if x.isalpha()]) < 3 or not (s.isupper() or s.islower()) or re.search(r"[\d.&/]", s): return s
    mots = s.lower().split(" ")
    for i, m in enumerate(mots):
        if m in PARTICULES and len(mots) > 1 and i < len(mots) - 1: continue
        mots[i] = re.sub(r"(^|[-'’])(\w)", lambda x: x[1] + x[2].upper(), m)
    return " ".join(mots)

def telephone(v, pays):
    """Renvoie (nouvelle valeur, à revoir)."""
    n = re.sub(r"[\s().\-/\u00a0\u202f]", "", v)
    if n.startswith("+"): return v, False
    if not re.fullmatch(r"\d+", n) or pays not in PAYS: return v, len(n) > 6
    ind, longueurs, groupes = PAYS[pays]
    if n.startswith("00" + ind): n = "0" + n[2 + len(ind):].lstrip("0")
    elif n.startswith("00"): return v, True
    if len(n) not in longueurs or n[0] != "0" or n[1] == "0": return v, len(n) > 6
    if pays == "FR" and n.startswith(FR_A_REVOIR): return v, True
    r, out = n[1:], []
    if not groupes: return "+" + ind + " " + r, False
    for g in groupes: out.append(r[:g]); r = r[g:]
    return "+" + ind + " " + " ".join(out), False

# Préparer les changements séparément pour permettre une relecture
# avant de donner à un autre outil le droit de les appliquer.
def proposer(carnet, regles):
    k = [c for c in carnet["containers"] if c["name"] == regles.get("carnet", "iCloud")]
    if len(k) != 1: raise SystemExit("ARRET : carnet cible absent ou ambigu (%d trouvé)" % len(k))
    cid, exclure = k[0]["id"], set(regles.get("exclure", []))
    org, lab, ops, revoir = regles.get("organisations", {}), regles.get("libelles", {}), [], []
    for ref, c in enumerate(sorted((x for x in carnet["contacts"] if x["container"] == cid), key=lambda x: x["id"]), 1):
        if ref in exclure: continue
        ch = []
        def add(field, a, b, **k):
            if a != b: ch.append(dict(field=field, before=a, after=b, **k))
        if c["type"] == 0:
            if regles.get("noms"): add("familyName", c["familyName"], casse(c["familyName"]))
            if regles.get("prenoms"): add("givenName", c["givenName"], casse(c["givenName"]))
        add("organizationName", c["organizationName"], org.get(c["organizationName"], c["organizationName"]))
        for i, p in enumerate(c["phones"]):
            if regles.get("telephones"):
                v, r = telephone(p["value"], regles.get("pays", ""))
                add("phone", p["value"], v, index=i)
                if r: revoir.append((ref, c, p["value"]))
            add("phoneLabel", p["label"], lab.get(p["label"], p["label"]), index=i)
        if ch: ops.append(dict(fiche=ref, id=c["id"], changes=ch))
    return dict(container=cid, ops=ops), revoir

def apercu(plan, revoir, carnet):
    h, par = html.escape, fiches(carnet)
    T = dict(familyName="Nom", givenName="Prénom", organizationName="Organisation", phone="Téléphone", phoneLabel="Libellé")
    L = {"_$!<Work>!$_": "Bureau", "_$!<Mobile>!$_": "Mobile", "_$!<Home>!$_": "Domicile"}
    nom = lambda c: h(" ".join(x for x in (c["givenName"], c["familyName"]) if x) or c["organizationName"] or "Sans nom")
    s = "<!DOCTYPE html><html lang=fr><meta charset=utf-8><title>Aperçu des modifications</title><style>:root{color-scheme:light dark}body{font:16px/1.5 -apple-system,sans-serif;max-width:800px;margin:32px auto;padding:0 16px}table{width:100%;border-collapse:collapse;table-layout:fixed}td{padding:3px 8px 3px 0;overflow-wrap:anywhere}section{border-bottom:1px solid #8884;padding:10px 0}</style>"
    s += "<h1>Aperçu des modifications</h1><p>%d fiches. Rien n’est encore modifié. Notez le numéro des fiches à exclure.</p>" % len(plan["ops"])
    for o in plan["ops"]:
        s += "<section><b>n° %d · %s</b><table>" % (o["fiche"], nom(par[o["id"]]))
        for c in o["changes"]: s += "<tr><td>%s<td>%s<td><b>%s</b></tr>" % (T[c["field"]], h(L.get(c["before"], c["before"]) or "(vide)"), h(L.get(c["after"], c["after"])))
        s += "</table></section>"
    s += "<h2>Numéros laissés tels quels, à revoir</h2>" + "".join("<p>n° %d · %s : %s</p>" % (r, nom(c), h(v)) for r, c, v in revoir)
    return s + "</html>"

if __name__ == "__main__":
    carnet, d = lire(sys.argv[1]), sys.argv[3]
    plan, revoir = proposer(carnet, lire(sys.argv[2]))
    ecrire(os.path.join(d, "plan.json"), plan); ecrire(os.path.join(d, "apercu.html"), apercu(plan, revoir, carnet))
    print("fiches à modifier", len(plan["ops"]), dict(collections.Counter(c["field"] for o in plan["ops"] for c in o["changes"])), "| numéros à revoir", len(revoir))
