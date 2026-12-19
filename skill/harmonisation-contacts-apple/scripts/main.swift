import Contacts
import CryptoKit
import Foundation

// Application locale de sauvegarde et d'harmonisation de contacts Apple.
// Aucune création, suppression ni fusion n'est codée. Aucun accès réseau. Les notes ne sont jamais lues.
// Modes : auth <res> | dump <dossier> <res> | apply <plan.json> <base.json> <journal.jsonl> <limite> <res>
// Les fichiers <res> ne contiennent que des comptages : un agent peut les lire sans voir de données personnelles.
let args = CommandLine.arguments
let store = CNContactStore()
typealias D = [String: Any]
func json(_ o: Any) -> Data { try! JSONSerialization.data(withJSONObject: o, options: [.sortedKeys, .withoutEscapingSlashes]) }
func sha(_ d: Data) -> String { SHA256.hash(data: d).map { String(format: "%02x", $0) }.joined() }
func put(_ d: Data, _ p: String) throws {
    try d.write(to: URL(fileURLWithPath: p), options: .atomic)
    try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: p)
}
func finish(_ r: D, _ code: Int32) -> Never { try? put(json(r), args.last!); exit(code) }

let simple: [(String, KeyPath<CNContact, String>)] = [
    ("namePrefix", \.namePrefix), ("givenName", \.givenName), ("middleName", \.middleName), ("familyName", \.familyName),
    ("previousFamilyName", \.previousFamilyName), ("nameSuffix", \.nameSuffix), ("nickname", \.nickname),
    ("organizationName", \.organizationName), ("departmentName", \.departmentName), ("jobTitle", \.jobTitle),
    ("phoneticGivenName", \.phoneticGivenName), ("phoneticMiddleName", \.phoneticMiddleName),
    ("phoneticFamilyName", \.phoneticFamilyName), ("phoneticOrganizationName", \.phoneticOrganizationName)]
let allKeys: [CNKeyDescriptor] = [
    CNContactNamePrefixKey, CNContactGivenNameKey, CNContactMiddleNameKey, CNContactFamilyNameKey, CNContactPreviousFamilyNameKey,
    CNContactNameSuffixKey, CNContactNicknameKey, CNContactOrganizationNameKey, CNContactDepartmentNameKey, CNContactJobTitleKey,
    CNContactPhoneticGivenNameKey, CNContactPhoneticMiddleNameKey, CNContactPhoneticFamilyNameKey, CNContactPhoneticOrganizationNameKey,
    CNContactTypeKey, CNContactPhoneNumbersKey, CNContactEmailAddressesKey, CNContactUrlAddressesKey, CNContactPostalAddressesKey,
    CNContactDatesKey, CNContactBirthdayKey, CNContactNonGregorianBirthdayKey, CNContactRelationsKey, CNContactSocialProfilesKey,
    CNContactInstantMessageAddressesKey, CNContactImageDataAvailableKey, CNContactImageDataKey].map { $0 as NSString }
    + [CNContactVCardSerialization.descriptorForRequiredKeys()]
let editKeys: [CNKeyDescriptor] = [CNContactGivenNameKey, CNContactFamilyNameKey, CNContactOrganizationNameKey, CNContactPhoneNumbersKey].map { $0 as NSString }

func dc(_ c: DateComponents?) -> Any {
    guard let c = c else { return NSNull() }
    return ["y": c.year ?? -1, "m": c.month ?? -1, "d": c.day ?? -1, "era": c.era ?? -1, "cal": c.calendar.map { "\($0.identifier)" } ?? ""] as D
}
func lv<T>(_ a: [CNLabeledValue<T>], _ f: (T) -> Any) -> [D] { a.map { ["id": $0.identifier, "label": $0.label ?? "", "value": f($0.value)] } }
func snap(_ c: CNContact) -> D {
    var r: D = ["id": c.identifier, "type": c.contactType.rawValue]
    for (n, k) in simple { r[n] = c[keyPath: k] }
    r["phones"] = lv(c.phoneNumbers) { $0.stringValue }
    r["emails"] = lv(c.emailAddresses) { $0 as String }
    r["urls"] = lv(c.urlAddresses) { $0 as String }
    r["postal"] = lv(c.postalAddresses) { [$0.street, $0.subLocality, $0.city, $0.subAdministrativeArea, $0.state, $0.postalCode, $0.country, $0.isoCountryCode] }
    r["dates"] = lv(c.dates) { dc($0 as DateComponents) }
    r["birthday"] = dc(c.birthday); r["birthdayNG"] = dc(c.nonGregorianBirthday)
    r["relations"] = lv(c.contactRelations) { $0.name }
    r["social"] = lv(c.socialProfiles) { [$0.urlString, $0.username, $0.userIdentifier, $0.service] }
    r["im"] = lv(c.instantMessageAddresses) { [$0.username, $0.service] }
    r["imageAvailable"] = c.imageDataAvailable
    r["image"] = c.imageData.map { sha($0) } ?? ""
    return r
}
func fetch(_ p: NSPredicate, _ keys: [CNKeyDescriptor]) throws -> [CNContact] {
    let q = CNContactFetchRequest(keysToFetch: keys); q.predicate = p; q.unifyResults = false; q.sortOrder = .none
    var out: [CNContact] = []
    try store.enumerateContacts(with: q) { c, _ in out.append(c) }
    return out
}
func one(_ id: String, _ keys: [CNKeyDescriptor]) throws -> CNContact? {
    let a = try fetch(CNContact.predicateForContacts(withIdentifiers: [id]), keys).filter { $0.identifier == id }
    return a.count == 1 ? a[0] : nil
}
// Copie sans identifiants de valeurs, pour la comparaison
func strip(_ s: D) -> D {
    var r = s
    for k in ["phones", "emails", "urls", "postal", "dates", "relations", "social", "im"] {
        r[k] = (s[k] as! [D]).map { e -> D in var x = e; x["id"] = nil; return x }
    }
    return r
}

func auth() {
    if CNContactStore.authorizationStatus(for: .contacts) == .notDetermined {
        let sem = DispatchSemaphore(value: 0)
        store.requestAccess(for: .contacts) { _, _ in sem.signal() }
        _ = sem.wait(timeout: .now() + 540)
    }
    let s = CNContactStore.authorizationStatus(for: .contacts).rawValue
    if s != 3 { finish(["ok": false, "statut": s, "raison": "acces non accorde"], 2) }
}

func dump(_ dir: String) throws -> Never {
    try FileManager.default.createDirectory(atPath: dir + "/images", withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
    var containers: [D] = [], contacts: [D] = [], groups: [D] = [], images = 0
    for k in try store.containers(matching: nil) {
        let cs = try fetch(CNContact.predicateForContactsInContainer(withIdentifier: k.identifier), allKeys)
        for c in cs {
            var s = snap(c); s["container"] = k.identifier; contacts.append(s)
            if let i = c.imageData { try put(i, dir + "/images/" + c.identifier.replacingOccurrences(of: ":", with: "_") + ".img"); images += 1 }
        }
        if !cs.isEmpty { try put(CNContactVCardSerialization.data(with: cs), dir + "/carnet-\(containers.count).vcf") }
        for g in try store.groups(matching: CNGroup.predicateForGroupsInContainer(withIdentifier: k.identifier)) {
            let m = try fetch(CNContact.predicateForContactsInGroup(withIdentifier: g.identifier), [CNContactGivenNameKey as NSString]).map { $0.identifier }.sorted()
            groups.append(["id": g.identifier, "name": g.name, "container": k.identifier, "members": m])
        }
        containers.append(["id": k.identifier, "name": k.name, "type": k.type.rawValue, "count": cs.count])
    }
    try put(json(["containers": containers, "contacts": contacts, "groups": groups]), dir + "/carnet.json")
    finish(["ok": true, "carnets": containers.count, "fiches": contacts.count, "groupes": groups.count, "images": images], 0)
}

func apply(_ planP: String, _ baseP: String, _ journalP: String, _ limit: Int) throws -> Never {
    let plan = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: planP))) as! D
    let base = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: baseP))) as! D
    let cid = plan["container"] as! String
    guard let cont = try store.containers(matching: CNContainer.predicateForContainers(withIdentifiers: [cid])).first,
          cont.identifier == cid else { finish(["ok": false, "raison": "carnet cible non conforme"], 3) }
    var byId: [String: D] = [:]
    for c in base["contacts"] as! [D] { byId[c["id"] as! String] = c }
    if !FileManager.default.fileExists(atPath: journalP) {
        FileManager.default.createFile(atPath: journalP, contents: nil, attributes: [.posixPermissions: 0o600])
    }
    let h = FileHandle(forWritingAtPath: journalP)!; try h.seekToEnd()
    func log(_ o: D) throws { var o = o; o["date"] = ISO8601DateFormatter().string(from: Date()); try h.write(contentsOf: json(o) + Data([10])); try h.synchronize() }
    var done = 0, changes = 0, idsChanged = 0, already = 0
    var noted: [D] = []
    func stop(_ why: String, _ f: Any) -> Never {
        try? log(["etat": "arret", "raison": why, "fiche": f])
        try? put(json(["container": cid, "ops": noted]), planP + ".notes.json")
        finish(["ok": false, "raison": why, "fiche": f, "faites": done, "champs": changes], 4)
    }
    for op in plan["ops"] as! [D] {
        if done >= limit { break }
        let id = op["id"] as! String, f = op["fiche"]!, ch = op["changes"] as! [D]
        guard let full = try one(id, allKeys), let edit = try one(id, editKeys), var b = byId[id] else { stop("fiche introuvable", f) }
        let owner = try store.containers(matching: CNContainer.predicateForContainerOfContact(withIdentifier: id))
        guard owner.count == 1, owner[0].identifier == cid, b["container"] as? String == cid else { stop("fiche hors du carnet cible", f) }
        b["container"] = nil
        let before = snap(full)
        // Reprise possible : une fiche déjà conforme au plan est simplement comptée.
        var goal = b, goalPhones = b["phones"] as! [D]
        for c in ch {
            let field = c["field"] as! String
            if field == "phone" || field == "phoneLabel" {
                let i = c["index"] as! Int
                if i < goalPhones.count { goalPhones[i][field == "phone" ? "value" : "label"] = c["after"] }
            } else { goal[field] = c["after"] }
        }
        goal["phones"] = goalPhones
        if json(strip(before)) == json(strip(goal)) { already += 1; continue }
        guard json(strip(before)) == json(strip(b)) else { stop("fiche modifiee depuis la sauvegarde", f) }
        var exp = before
        var phones = before["phones"] as! [D]
        let m = edit.mutableCopy() as! CNMutableContact
        for c in ch {
            let field = c["field"] as! String, av = c["before"] as! String, ap = c["after"] as! String
            switch field {
            case "givenName": guard m.givenName == av else { stop("valeur avant inattendue", f) }; m.givenName = ap; exp[field] = ap
            case "familyName": guard m.familyName == av else { stop("valeur avant inattendue", f) }; m.familyName = ap; exp[field] = ap
            case "organizationName": guard m.organizationName == av else { stop("valeur avant inattendue", f) }; m.organizationName = ap; exp[field] = ap
            case "phone", "phoneLabel":
                let i = c["index"] as! Int
                guard i < m.phoneNumbers.count, i < phones.count else { stop("rang telephone invalide", f) }
                let l = m.phoneNumbers[i]
                guard l.identifier == phones[i]["id"] as? String else { stop("identifiant telephone inattendu", f) }
                if field == "phone" {
                    guard l.value.stringValue == av else { stop("valeur avant inattendue", f) }
                    m.phoneNumbers[i] = l.settingValue(CNPhoneNumber(stringValue: ap)); phones[i]["value"] = ap
                } else {
                    guard (l.label ?? "") == av else { stop("libelle avant inattendu", f) }
                    m.phoneNumbers[i] = l.settingLabel(ap); phones[i]["label"] = ap
                }
                exp["phones"] = phones
            default: stop("champ non autorise", f)
            }
        }
        try log(["etat": "avant", "fiche": f, "id": id, "changes": ch, "snapshot": before])
        let r = CNSaveRequest(); r.update(m)
        do { try store.execute(r) } catch {
            // 134092 : la fiche contient une note et l'application n'a pas le droit Apple de lire les notes.
            // L'écriture est sans effet (vérifié ci-dessous) ; la fiche est mise de côté pour l'app Contacts.
            let code = (error as NSError).code
            guard code == 134092, let same = try one(id, allKeys), json(snap(same)) == json(before) else { stop("ecriture refusee code \(code)", f) }
            try log(["etat": "note", "fiche": f, "id": id]); noted.append(op); continue
        }
        guard let a = try one(id, allKeys) else { stop("relecture impossible", f) }
        let after = snap(a)
        try log(["etat": "relu", "fiche": f, "id": id, "snapshot": after])
        guard json(strip(after)) == json(strip(exp)) else { stop("relecture non conforme", f) }
        if json(after) != json(exp) { idsChanged += 1 }
        try log(["etat": "verifie", "fiche": f, "id": id])
        done += 1; changes += ch.count
    }
    try put(json(["container": cid, "ops": noted]), planP + ".notes.json")
    finish(["ok": true, "faites": done, "champs": changes, "deja_conformes": already, "avec_note": noted.count, "identifiants_de_valeurs_changes": idsChanged], 0)
}

guard args.count >= 3 else { exit(64) }
auth()
do {
    switch args[1] {
    case "auth": finish(["ok": true, "statut": 3], 0)
    case "dump": try dump(args[2])
    case "apply" where args.count == 7: try apply(args[2], args[3], args[4], Int(args[5])!)
    default: finish(["ok": false, "raison": "usage"], 64)
    }
} catch { finish(["ok": false, "raison": "erreur \((error as NSError).domain) \((error as NSError).code)"], 5) }
