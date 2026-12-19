#!/bin/zsh
# build.sh <dossier de travail> : compile l'application et demande l'accès aux contacts
set -e; umask 077
H="${0:A:h}"; A="$1/Harmonisation Contacts.app"; mkdir -p "$A/Contents/MacOS"
cat > "$A/Contents/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>local.harmonisation.contacts</string>
<key>CFBundleName</key><string>Harmonisation Contacts</string>
<key>CFBundleExecutable</key><string>harmonisation</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>LSUIElement</key><true/>
<key>NSContactsUsageDescription</key><string>Sauvegarder puis harmoniser vos fiches. Traitement uniquement sur ce Mac.</string>
</dict></plist>
P
swiftc -O "$H/main.swift" -o "$A/Contents/MacOS/harmonisation"
codesign -s - --force "$A"
[ "$2" = "--sans-autorisation" ] || { open -n -W "$A" --args auth "$1/res-auth.json"; cat "$1/res-auth.json"; echo; }
