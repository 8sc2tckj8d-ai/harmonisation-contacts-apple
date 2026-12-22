#!/usr/bin/env python3
"""comparer_export.py <carnet avant> <plan.json> <export iCloud.com .vcf> <en-retard.json>
Vérifie ce que le SERVEUR contient, et liste les fiches restées à l'ancienne version."""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *
chiffres = lambda v: re.sub(r"[^\d+]", "", v)

def sig(c, serveur=False):
    # Comparer les chiffres indépendamment des espaces et de l’ordre,
    # tout en conservant les répétitions pour repérer un doublon.
    tel = [v for _, v in c["phones"]] if serveur else [p["value"] for p in c["phones"]]
    return tuple(nfc(c[f]).strip() for f in NOMS) + (tuple(sorted(map(chiffres, tel))),)

def comparer(carnet, plan, cartes):
    ids = [c["id"] for c in carnet["contacts"] if c["container"] == plan["container"]]
    a, ops = fiches(carnet), {o["id"]: o for o in plan["ops"]}
    z = {i: appliquer(a[i], ops[i]["changes"]) if i in ops else a[i] for i in ids}
    old, new = {i: sig(a[i]) for i in ids}, {i: sig(z[i]) for i in ids}
    em = {i: tuple(sorted(x["value"].lower() for x in a[i]["emails"])) for i in ids}
    cs, ce = [sig(c, True) for c in cartes], [tuple(sorted(c["emails"])) for c in cartes]
    libre, pair = set(range(len(cartes))), {}
    fin9 = lambda s: {x[-9:] for x in s[3]}
    bas = lambda s: (s[0].casefold(), s[1].casefold())
    for cond in (lambda i, k: cs[k] in (new[i], old[i]) and ce[k] == em[i], lambda i, k: cs[k] in (new[i], old[i]),
                 lambda i, k: bas(cs[k]) == bas(new[i]) != ("", "") and (fin9(cs[k]) & fin9(new[i]) or set(ce[k]) & set(em[i]))):
        for i in ids:
            h = [k for k in libre if cond(i, k)] if i not in pair else []
            if len(h) == 1 or (h and len({(cs[k], ce[k]) for k in h}) == 1): pair[i] = h[0]; libre.discard(h[0])
    r, retard = collections.Counter(), []
    for i, o in ops.items():
        if i not in pair: r["non retrouvée dans l'export"] += 1; continue
        s = cartes[pair[i]]
        tel = lambda c: [(nfc(p["label"]), nfc(p["value"])) for p in c["phones"]]
        chg = {c["index"] for c in o["changes"] if c["field"] == "phoneLabel"}
        def egal(c):
            return all(s[f] == nfc(c[f]) for f in NOMS) and sorted(v for _, v in s["phones"]) == sorted(v for _, v in tel(c)) \
                and all(tel(c)[k] in [(nfc(l), v) for l, v in s["phones"]] for k in chg)
        e = "à jour" if egal(z[i]) else "ancienne version" if egal(a[i]) else "autre différence"
        r[e] += 1
        champ = next((f for f in NOMS if z[i][f]), None)
        if e != "à jour" and champ:
            retard.append(dict(fiche=o["fiche"], id=i, etat=e, champ=champ, attendu=dict({f: z[i][f] for f in NOMS}, phones=[[p["label"], p["value"]] for p in z[i]["phones"]])))
    return r, retard, len(libre), len(ids) - len(pair)

if __name__ == "__main__":
    r, retard, l1, l2 = comparer(lire(sys.argv[1]), lire(sys.argv[2]), vcards(sys.argv[3]))
    for k, v in r.items(): print(v, k)
    print("cartes serveur sans correspondance", l1, "| fiches Mac sans correspondance", l2)
    ecrire(sys.argv[4], dict(ops=retard)); print("à relancer", len(retard))
