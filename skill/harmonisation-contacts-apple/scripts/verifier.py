#!/usr/bin/env python3
"""verifier.py <carnet avant> <carnet après> <plan.json> : compare TOUT le carnet. Code 1 au moindre écart."""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *

def verifier(A, Z, plan):
    a, z, ops = fiches(A), fiches(Z), {o["id"]: o["changes"] for o in plan["ops"]}
    tri = lambda g: sorted(g, key=str)
    # Un plan correct peut malgré tout avoir fait disparaître une fiche
    # hors périmètre. Comparer aussi les groupes et les conteneurs.
    structure = set(a) == set(z) and A["containers"] == Z["containers"] and tri(A["groups"]) == tri(Z["groups"])
    r = collections.Counter()
    for i, c in a.items():
        qui, n = "modifiée" if i in ops else "hors plan", z.get(i)
        if n is None: r[qui, "ABSENTE"] += 1; continue
        e, n = sans_ids(appliquer(c, ops.get(i, []))), sans_ids(n)
        if e == n: r[qui, "conforme"] += 1; continue
        # L'app Contacts ajoute un libellé générique quand on change un numéro sans libellé.
        if i in ops and len(e["phones"]) == len(n["phones"]):
            for x in ops[i]:
                if x["field"] == "phone" and e["phones"][x["index"]]["label"] == "": n["phones"][x["index"]]["label"] = ""
        r[qui, "conforme, libellé générique ajouté par Contacts" if e == n else "ECART"] += 1
    return structure, r

if __name__ == "__main__":
    s, r = verifier(*(lire(p) for p in sys.argv[1:4]))
    print("structure (fiches, carnets, groupes, appartenances) identique :", s)
    for k, v in sorted(r.items()): print(v, *k)
    sys.exit(0 if s and not any(k[1] in ("ECART", "ABSENTE") for k in r) else 1)
