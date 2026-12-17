[app]

# Nom affiché de l'appli et nom du paquet Android
title = X4LT
package.name = x4lt
package.domain = org.x4lt

# Code source (ce dossier). Les modules partagés (licence.py, ed25519_pur.py, marque.py,
# chemins.py) sont copiés ici par le workflow GitHub Actions avant la compilation.
source.dir = .
source.include_exts = py,json

version = 1.2

# Python pur + Kivy (interface tactile). Pas de réseau à l'étape 1.
requirements = python3,kivy,certifi

orientation = portrait
fullscreen = 0

# Préparé pour l'étape 2 (outils réseau) — sans effet tant qu'on n'ouvre pas le réseau.
android.permissions = INTERNET

# Cibles Android
android.api = 33
android.minapi = 21
android.archs = arm64-v8a

# Accepter automatiquement les licences du SDK Android (compilation sans interaction)
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 0
