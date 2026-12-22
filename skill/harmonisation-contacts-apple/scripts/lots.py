#!/usr/bin/env python3
"""lots.py appliquer|retoucher <liste.json> <journal.jsonl> [--limite N] [--debut N] [--taille 6] [--attente 18]
Petits lots espacés : le Mac envoie vers iCloud environ 10 s après une modification, et perd celles faites pendant l'envoi."""
import argparse, json, os, re, subprocess, sys, time
P = 'process == "AddressBookSourceSync" AND subsystem == "com.apple.contacts.carddav"'

def envois(debut):
    t = subprocess.run(["/usr/bin/log", "show", "--start", debut, "--style", "compact", "--predicate", P], capture_output=True, text=True).stdout
    return sum(int(x) for x in re.findall(r"copyLocalETagsForURLs:\((\d+) items\)inFolder", t)), len(re.findall(r"HTTPStatusErrorDomain Code=403", t))

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("mode", choices=("appliquer", "retoucher")); p.add_argument("liste"); p.add_argument("journal")
    for n, d in (("limite", 10**6), ("debut", 0), ("taille", 6), ("attente", 18)): p.add_argument("--" + n, type=int, default=d)
    a = p.parse_args(); total = len(json.load(open(a.liste, encoding="utf-8"))["ops"]); js = os.path.join(os.path.dirname(os.path.abspath(__file__)), "contacts.js")
    i, fin = a.debut, min(total, a.debut + a.limite)
    # Espacer les lots laisse du temps à la synchronisation. Les traces
    # locales restent un indice à recouper avec un export du serveur.
    while i < fin:
        n, t, d = min(a.taille, fin - i), time.time(), time.strftime("%Y-%m-%d %H:%M:%S")
        r = subprocess.run(["osascript", "-l", "JavaScript", js, a.mode, a.liste, a.journal, str(i), str(n)], capture_output=True, text=True)
        if '"ok":true' not in r.stdout: print("ARRET", (r.stdout or r.stderr)[:200]); sys.exit(1)
        time.sleep(max(8, a.attente - (time.time() - t))); c, f = envois(d)
        print("fiches %d à %d / %d : %s | confirmées par iCloud : %d | refus 403 : %d" % (i + 1, i + n, total, r.stdout.strip(), c, f), flush=True); i += n
