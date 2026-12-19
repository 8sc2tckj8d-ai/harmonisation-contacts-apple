"""Contacts fictifs uniquement (numéros réservés à la fiction par l'Arcep)."""
import copy, os, sys, tempfile, unittest
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skill", "harmonisation-contacts-apple", "scripts"))
from plan import casse, telephone, proposer, apercu
from verifier import verifier
from comparer_export import comparer
from commun import appliquer, vcards

def fiche(i, nom, prenom, tel, label="", org="", k="K", typ=0, mail=None):
    return dict(id=i, container=k, type=typ, familyName=nom, givenName=prenom, organizationName=org, image="",
                phones=[dict(id="p" + i, label=label, value=tel)] if tel else [], emails=[dict(id="e", label="", value=mail)] if mail else [])
CARNET = dict(containers=[dict(id="K", name="iCloud", type=3), dict(id="L", name="On My Mac", type=1)], groups=[dict(id="g", members=["a"])], contacts=[
    fiche("a", "EXEMPLE", "ALICE", "01 99 00 12 34", "portable"), fiche("b", "Témoin", "Bob", "+33 6 39 98 00 01", mail="bob@example.org"),
    fiche("c", "", "", "0262 00 00 00", org="UNIV TEST", typ=1), fiche("d", "EXEMPLE", "Local", "0199001234", k="L"), fiche("e", "FICTIF", "Eve", "0639980002")])
REGLES = dict(carnet="iCloud", pays="FR", noms=True, prenoms=True, telephones=True, organisations={"UNIV TEST": "Université Test"}, libelles={"portable": "_$!<Mobile>!$_"})

class T(unittest.TestCase):
    def setUp(self): self.plan, self.revoir = proposer(CARNET, REGLES)
    def apres(self):
        z, ops = copy.deepcopy(CARNET), {o["id"]: o["changes"] for o in self.plan["ops"]}
        z["contacts"] = [appliquer(c, ops.get(c["id"], [])) for c in z["contacts"]]; return z
    def test_casse(self):
        for a, b in (("DUPONT-D'EXEMPLE", "Dupont-D'Exemple"), ("DE LA TOUR", "de la Tour"), ("McExemple", "McExemple"), ("LI", "LI"), ("éloïse", "Éloïse"), ("A.B.C", "A.B.C")): self.assertEqual(casse(a), b)
    def test_telephone(self):
        for v, p, r in (("01.99.00.12.34", "FR", ("+33 1 99 00 12 34", False)), ("0033 1 99 00 12 34", "FR", ("+33 1 99 00 12 34", False)), ("+33199001234", "FR", ("+33199001234", False)),
                        ("0590 00 00 00", "FR", ("0590 00 00 00", True)), ("0800 000 000", "FR", ("0800 000 000", True)), ("3631", "FR", ("3631", False)), ("0044 20 7946 0000", "FR", ("0044 20 7946 0000", True)),
                        ("079 000 00 00", "CH", ("+41 79 000 00 00", False)), ("0199001234", "XX", ("0199001234", True))): self.assertEqual(telephone(v, p), r)
    def test_plan(self):
        self.assertEqual({o["id"] for o in self.plan["ops"]}, {"a", "c", "e"})  # ni fiche déjà correcte, ni carnet local
        self.assertEqual(len(self.revoir), 2)  # 0262 et 0639 : à revoir, non convertis
        self.assertEqual(len(proposer(CARNET, dict(REGLES, exclure=[1]))[0]["ops"]), 2)
        with self.assertRaises(SystemExit): proposer(CARNET, dict(REGLES, carnet="Absent"))
        x = copy.deepcopy(CARNET); x["contacts"][0]["givenName"] = "<script>"; self.assertNotIn("<script>", apercu(*proposer(x, REGLES), x))
    def test_verifier(self):
        z = self.apres(); s, r = verifier(CARNET, z, self.plan); self.assertTrue(s); self.assertFalse([k for k in r if k[1] != "conforme"])
        z["contacts"][1]["image"] = "x"; self.assertEqual(verifier(CARNET, z, self.plan)[1]["hors plan", "ECART"], 1)
        z["contacts"].pop(); s, r = verifier(CARNET, z, self.plan); self.assertFalse(s); self.assertEqual(r["modifiée", "ABSENTE"], 1)
    def test_export(self):
        def export(contacts):
            t = ""
            for c in contacts:
                t += "BEGIN:VCARD\r\nVERSION:3.0\r\nN:%s;%s;;;\r\nFN:x\r\n" % (c["familyName"], c["givenName"]) + ("ORG:%s;\r\n" % c["organizationName"] if c["organizationName"] else "")
                for p in c["phones"]: t += "TEL;type=CELL;type=VOICE:%s\r\n" % p["value"] if p["label"].startswith("_$") else "item1.TEL:%s\r\nitem1.X-ABLabel:%s\r\n" % (p["value"], p["label"])
                for e in c["emails"]: t += "EMAIL:%s\r\n" % e["value"]
                t += "END:VCARD\r\n"
            with tempfile.TemporaryDirectory() as d:
                with open(d + "/x.vcf", "w", encoding="utf-8", newline="") as f: f.write(t)
                return vcards(d + "/x.vcf")
        k = lambda c: [x for x in c["contacts"] if x["container"] == "K"]
        r, late, l1, l2 = comparer(CARNET, self.plan, export(k(self.apres()))); self.assertEqual((r["à jour"], late, l1, l2), (3, [], 0, 0))
        m = k(self.apres()); m[0] = k(CARNET)[0]
        r, late, l1, l2 = comparer(CARNET, self.plan, export(m)); self.assertEqual((r["à jour"], r["ancienne version"], l1, l2), (2, 1, 0, 0)); self.assertEqual(late[0]["attendu"]["familyName"], "Exemple")

if __name__ == "__main__": unittest.main()
