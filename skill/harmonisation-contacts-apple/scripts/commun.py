"""Fonctions partagées. Les scripts n'affichent que des comptages : les données restent dans les fichiers locaux."""
import copy, json, os, re, unicodedata
NOMS = ("familyName", "givenName", "organizationName")
nfc = lambda s: unicodedata.normalize("NFC", s)

def lire(p):
    with open(p, encoding="utf-8") as f: return json.load(f)

def ecrire(p, o):
    with os.fdopen(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        f.write(o) if isinstance(o, str) else json.dump(o, f, ensure_ascii=False)

def fiches(carnet): return {c["id"]: c for c in carnet["contacts"]}

def appliquer(fiche, changes):
    # Les listes de numéros sont imbriquées. Une copie superficielle
    # modifierait aussi la référence utilisée pour vérifier le résultat.
    e = copy.deepcopy(fiche)
    for c in changes:
        if c["field"] == "phone": e["phones"][c["index"]]["value"] = c["after"]
        elif c["field"] == "phoneLabel": e["phones"][c["index"]]["label"] = c["after"]
        else: e[c["field"]] = c["after"]
    return e

def sans_ids(c):
    return {k: [{q: v for q, v in x.items() if q != "id"} for x in w] if isinstance(w, list) and w and isinstance(w[0], dict) else w for k, w in c.items()}

def vcards(p):
    with open(p, encoding="utf-8") as f: t = re.sub(r"\r?\n[ \t]", "", f.read())
    un = lambda s: nfc(re.sub(r"\\(.)", lambda m: "\n" if m[1] in "nN" else m[1], s))
    sp = lambda s: [un(x) for x in re.split(r"(?<!\\);", s)]
    out = []
    for b in t.split("BEGIN:VCARD")[1:]:
        lab = {a: un(v) for a, v in re.findall(r"^(item\d+)\.X-ABLabel[^:]*:(.*?)\r?$", b, re.M)}
        c = dict(familyName="", givenName="", organizationName="", phones=[], emails=[])
        for it, k, a, v in re.findall(r"^(?:(item\d+)\.)?([A-Z-]+)([^:\r\n]*):(.*?)\r?$", b, re.M):
            if k == "N": c["familyName"], c["givenName"] = (sp(v) + ["", ""])[:2]
            elif k == "ORG": c["organizationName"] = sp(v)[0]
            elif k == "EMAIL": c["emails"].append(un(v).lower())
            elif k == "TEL":
                T = a.upper()
                l = lab.get(it) or ("iPhone" if "IPHONE" in T else "_$!<Mobile>!$_" if "CELL" in T else "_$!<Work>!$_" if "WORK" in T else "_$!<Home>!$_" if "HOME" in T else "")
                c["phones"].append((l, un(v)))
        out.append(c)
    return out
