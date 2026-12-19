// osascript -l JavaScript contacts.js controler|appliquer|retoucher <liste.json> <journal.jsonl> <début> <nombre>
// Pilote l'app Contacts pour les fiches avec note. Ne lit jamais les notes. N'affiche que des comptages.
ObjC.import('Foundation')
function run(a) {
  const mode = a[0], K = Application('Contacts')
  const L = JSON.parse($.NSString.stringWithContentsOfFileEncodingError(a[1], 4, null).js).ops.slice(+a[3], +a[3] + +a[4])
  const N = { givenName: 'firstName', familyName: 'lastName', organizationName: 'organization' }, s = x => x == null ? '' : x
  const fm = $.NSFileManager.defaultManager
  if (!fm.fileExistsAtPath(a[2])) fm.createFileAtPathContentsAttributes(a[2], $.NSData.data, $({ NSFilePosixPermissions: 0o600 }))
  const h = $.NSFileHandle.fileHandleForWritingAtPath(a[2]); h.seekToEndOfFile
  const log = o => { o.date = new Date().toISOString(); o.voie = 'app Contacts'; h.writeData($(JSON.stringify(o) + '\n').dataUsingEncoding(4)); h.synchronizeFile }
  const etat = p => { const i = p.phones.id(), v = p.phones.value(), l = p.phones.label(); return { givenName: s(p.firstName()), familyName: s(p.lastName()), organizationName: s(p.organization()), phones: i.map((x, k) => ({ id: x, value: s(v[k]), label: s(l[k]) })) } }
  const val = (e, c) => c.field in N ? e[c.field] : !e.phones[c.index] ? undefined : c.field === 'phone' ? e.phones[c.index].value : e.phones[c.index].label
  const n = { faites: 0, deja: 0 }
  const fin = (ok, raison, o) => { if (!ok) log({ etat: 'arret', raison, fiche: o.fiche, id: o.id }); return JSON.stringify(Object.assign({ ok }, ok ? {} : { raison, fiche: o.fiche }, n)) }
  for (const o of L) {
    const p = K.people.byId(o.id); let e
    try { if (p.id() !== o.id) throw 0; e = etat(p) } catch (x) { return fin(false, 'fiche introuvable', o) }
    if (mode === 'retoucher') {
      // Une vraie modification suivie de son retrait immédiat : seule la valeur finale part vers iCloud.
      const w = o.attendu[o.champ], ok = (q, v) => Object.keys(N).every(k => q[k] === (k === o.champ ? v : o.attendu[k])) && q.phones.length === o.attendu.phones.length && q.phones.every((x, i) => x.value === o.attendu.phones[i][1])
      if (!ok(e, w)) return fin(false, 'etat inattendu', o)
      log({ etat: 'retouche', fiche: o.fiche, id: o.id, champ: o.champ, valeur: w })
      let bon = false
      try { p[N[o.champ]] = w + ' '; K.save(); bon = ok(etat(p), w + ' ') } finally { p[N[o.champ]] = w; K.save() }
      if (!bon || !ok(etat(p), w)) return fin(false, 'relecture non conforme', o)
      n.faites++; continue
    }
    if (o.changes.every(c => val(e, c) === c.after)) { n.deja++; continue }
    if (!o.changes.every(c => val(e, c) === c.before)) return fin(false, 'valeur avant inattendue', o)
    if (mode === 'controler') { n.faites++; continue }
    if (mode !== 'appliquer') return fin(false, 'mode inconnu', o)
    log({ etat: 'avant', fiche: o.fiche, id: o.id, changes: o.changes, snapshot: e })
    const x = JSON.parse(JSON.stringify(e))
    try {
      for (const c of o.changes) {
        if (c.field in N) { p[N[c.field]] = c.after; x[c.field] = c.after; continue }
        const t = p.phones.byId(e.phones[c.index].id), k = c.field === 'phone' ? 'value' : 'label'
        t[k] = c.after; x.phones[c.index][k] = c.after
      }
      K.save()
    } catch (r) { return fin(false, 'ecriture refusee ' + (r.errorNumber || ''), o) }
    if (JSON.stringify(etat(p)) !== JSON.stringify(x)) return fin(false, 'relecture non conforme', o)
    log({ etat: 'verifie', fiche: o.fiche, id: o.id }); n.faites++
  }
  return fin(true)
}
