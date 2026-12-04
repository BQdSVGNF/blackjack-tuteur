# fsociety: contexte pour reprendre le projet dans une nouvelle session

> Le projet vit maintenant dans le dépôt `blackjack-tuteur`, dossier `assistant-local/fsociety/`
> (l'ancien `outil/` est à la racine de ce dossier, `dev/` à côté). Les dossiers `reference/` et `demo/`
> (vidéos, captures) sont restés dans le .zip d'origine.
> Dernière mise à jour : version 3.0 (+ correctif des apostrophes typographiques).

## 1. Le projet en bref

Un multitool console pour Windows, en **PowerShell** (5.1 et 7), sur le thème de **MR. ROBOT** :
- Marque : **fsociety**. Signature : **« made by CLM »**.
- L'utilisateur parle français, tout le texte du tool est en français.
- Lancement : `lancer.bat` (ouvre Windows Terminal en plein écran avec `wt -F`, sinon la console classique).
- Installation : `installer.bat` (copie dans `%LOCALAPPDATA%\fsociety` et crée un raccourci avec icône sur le bureau).

### Déroulé à l'écran
1. **Pluie « matrix » rouge et blanche**, dense (2 gouttes par colonne), environ 7 s.
2. **« made by CLM »** dans la police figlet *slant*, en rouge, de taille modérée comme dans la vidéo de référence. Il apparaît de gauche à droite puis clignote.
3. **« B I E N V E N U E   S U R »** tapé lettre par lettre au centre.
4. **Écran principal**, copié sur la vidéo TikTok de référence (`reference/`) :
   - **Logo fsociety en lettres pleines faites de `$`** : lettres blanches, « f » rouge, le bas des lettres qui **coule en sang** (coulures rouges/roses/blanches animées).
   - Le logo **scintille rouge/blanc** avec des glitchs. Il fait environ 60 % de la largeur ; l'utilisateur l'a trouvé trop gros à 80 %.
   - **Deux panneaux** : **Network** (onglet bordé de rouge, cadre gris, noms en rouge) et **Osint** (onglet bordé de gris, cadre rouge, noms en blanc).
   - Navigation aux flèches ; l'élément sélectionné est surligné en rouge avec un `►`.
   - Sous les panneaux : une ligne de description de l'outil, puis un pied de page avec les touches, puis un prompt de style Kali `┌──(root@fsociety)-[~/CLM]`.
5. Quitter : **« goodbye, friend. »**

### Exigences de l'utilisateur
- Plein écran au lancement. **F11 bascule en fenêtre et inversement, sans aucun bug d'affichage**. Tout est recalculé à chaque changement de taille, y compris pendant l'intro, dans les outils et pendant une saisie.
- En petite fenêtre : mise en page compacte (onglet intégré au cadre) et listes qui défilent (`▲▼` et compteur `x-y / n`). Minimum 86×24, sinon un message demande d'agrandir.
- Une vidéo de démo du résultat à chaque livraison.
- Livraison en **.zip** installable sur PC.

## 2. Les 33 outils (tous fonctionnels en v3)

**Network**
| Id | Outil | Implémentation |
|---|---|---|
| 01 | Ip Port Scanner | TcpClient.BeginConnect par lots de 300, timeout 900 ms, ports courants par défaut ou plages `1-1024,80` |
| 02 | Ip Pinger | Net.NetworkInformation.Ping ×4 |
| 03 | Traceroute | Ping avec un TTL croissant |
| 04 | Dns Lookup | DNS-over-HTTPS `dns.google/resolve` (A, AAAA, CNAME, MX, NS, TXT, SOA, CAA), repli sur `[Net.Dns]` |
| 05 | Reverse Dns | GetHostEntry + PTR via DoH |
| 06 | Mac Lookup | `api.macvendors.com` (1 requête/s) ; vide = cartes locales |
| 07 | Ssl Checker | SslStream ; sujet, émetteur, dates, SAN |
| 08 | Proxy Checker | HttpWebRequest via WebProxy vers `api.ipify.org` ; un proxy ou un fichier .txt |
| 09 | Network Scanner | /24 local : SendPingAsync ×254, GetHostEntryAsync, MAC via Get-NetNeighbor ou `arp -a` |
| 10 | Banner Grabber | TCP (TLS sur 443/8443/993/995/465), envoie `HEAD /` sur les ports HTTP |
| 11 | Http Headers | En-têtes + note de A+ à F sur 6 en-têtes de sécurité |
| 12 | Ip Config | Get-NetIPAddress, passerelle, DNS |
| 13 | Public Ip | ipify + `ipwho.is` |
| 14 | Ip Geolocation | `ipwho.is` |
| 15 | Url Expander | suit les redirections une par une (HEAD, puis GET si besoin) |
| 16 | Wifi Info | `netsh wlan show interfaces` et `show networks mode=bssid` (jamais les mots de passe) |

**Osint** (sources publiques uniquement)
| Id | Outil | Implémentation |
|---|---|---|
| 17 | Email Breach Checker | `api.xposedornot.com/v1/check-email/` (404 = aucune fuite) |
| 18 | Password Leak Check | HIBP `api.pwnedpasswords.com/range/` en k-anonymat (seuls 5 caractères du SHA-1 sont envoyés) + note de solidité |
| 19 | Email Validator | syntaxe, MX via DoH, liste de domaines jetables, Gravatar |
| 20 | Phone Number Lookup | **hors ligne** : table d'indicatifs, détail FR (mobile/fixe/région, plages de démarchage) |
| 21 | Username Finder | 24 sites (code 404 / `[]` / `null` / texte marqueur), plus des liens à vérifier à la main (Insta, TikTok, X…) |
| 22 | Domain Whois | RDAP `rdap.org/domain/` : âge, registrar, NS, DNSSEC ; alerte si le domaine a moins de 180 jours |
| 23 | Subdomain Finder | `crt.sh` JSON, analysé par regex (corps parfois énorme) |
| 24 | Wayback Machine | API CDX `limit=1` et `limit=-1`, analysée par regex |
| 25 | File Metadata Viewer | infos fichier, propriétaire, signature, **EXIF + GPS** via System.Drawing |
| 26 | Password Generator | RandomNumberGenerator, effet de décryptage |
| 27 | Hash Identifier | longueur et préfixe (`$2b$`, `$6$`…) |
| 28 | Hash Tool | MD5 / SHA1 / SHA256 / SHA512 d'un texte |
| 29 | File Hasher | Get-FileHash |
| 30 | Text Encoder/Decoder | Base64, URL, Hex, Binaire, Morse ; copie dans le presse-papiers |
| 31 | **Crypter / Decrypter** | AES-256-CBC + HMAC-SHA256 (encrypt-then-MAC), PBKDF2-SHA256 200 000 tours. Format : `FSOC1` + sel(16) + IV(16) + chiffré + tag(32). Texte → Base64 ; fichiers → `.fsoc` ; jamais d'écrasement |
| 32 | Classic Ciphers | César (+ force brute), ROT13, Vigenère, Atbash |
| 33 | Archive Tool | Compress-Archive / Expand-Archive |

Ajouter un outil : une ligne `T 'NN' 'Nom' 'description' { Ma-Fonction }` dans `$Panels`, plus la fonction. Les helpers sont `Read-Input`, `Read-Menu`, `Write-KV`, `Write-Good`, `Write-Bad`, `Write-Note`, `Out-Line`, `Get-Web`, `Get-Json`, `Resolve-Doh`, `Show-Progress`.

## 3. Architecture de `outil/fsociety.ps1` (environ 2 000 lignes, UTF-8 **avec BOM**)

1. **En-tête** : paramètres `-SkipIntro`, `-NoFullscreen`, `-InWT` ; `$Theme` (couleurs ANSI truecolor, fond noir forcé) ; helpers `W`, `At`, `CenterCol`.
2. **Logo**
   - `$MaskSrc` : masque 320×37 (`#` = blanc, `f` = rouge), généré par `dev/mkmask.py` (Inter Black + flou + seuil = lettres « bulle »).
   - `Scale-Mask` le redimensionne à la taille de l'écran ; `Build-Logo` ajoute les coulures (mises en cache par largeur).
   - `Get-LogoRows` met en cache les lignes par mode (`normal`, `red`, `white`, `dim`) ; `Draw-Logo` gère le bruit et le décalage des glitchs ; `Update-Drips` anime les coulures.
3. **Console** : `Initialize-Console` (VT, UTF-8, TLS 1.2), `Enter-Fullscreen` (F11 dans WT ; ShowWindow + Alt+Entrée dans conhost), `Switch-Fullscreen`, `Clear-Screen` (2J + 3J), **`Test-Resized`** (attend la fin du redimensionnement).
4. **Intro** : `Invoke-Rain` (se réinitialise si la taille change), `Invoke-MadeBy` / `Draw-MadeBy`.
5. **UI**
   - `Update-Layout` choisit onglets 3 lignes ou compacts et le nombre de lignes visibles (17 → 6), puis la taille du logo. Il renvoie `$false` si la fenêtre est trop petite, ce qui déclenche `Wait-ForBigger`.
   - `Draw-PanelFrame`, `Draw-Item`, `Draw-Desc`, `Draw-Footer`, `Show-Main`, `Read-Choice` (flèches, PgUp/PgDn, Home/End, Tab, numéro direct ; renvoie `__resize` en cas de redimensionnement).
6. **Écrans d'outils** : tout passe par `Out-Line`, qui mémorise les lignes dans `$script:ModLog`. `Draw-ModuleScreen` redessine tout après un redimensionnement. `Read-Input` est un éditeur de ligne maison (Échap = annuler, `-Secret` = `*`).
7. **Outils** (sections Network, Osint, Crypto), puis la **boucle MAIN**.

## 4. Pièges PowerShell déjà rencontrés : à revérifier après chaque modification

- **Les noms de variables ne distinguent pas majuscules et minuscules** : `$C` = `$c`, `$R` = `$r`, `$N` = `$n`. C'est pour ça que la table de couleurs s'appelle `$Theme`.
- **Apostrophes et guillemets typographiques** (’ ‘ “ ”) : PowerShell les traite comme `'` et `"`. Une seule dans un texte casse l'analyse de tout le fichier (c'était l'erreur de la v3). N'utiliser que `'` (doublé `''` dans les chaînes entre apostrophes).
- **Portée dynamique** : une variable locale d'une fonction masque une variable globale de même nom pour les fonctions qu'elle appelle. Ne pas réutiliser les noms globaux (`$UA`, `$Theme`, `$Panels`…).
- Pour renvoyer un tableau sans qu'il soit déroulé : `return , $x`. Les tableaux 2D se lisent `$m[$r, $c]`.
- Pas de `$input`, `$args`, `$host`, `$matches`, `$pwd`, `$IsWindows` comme variables.
- `"$var:"` dans une chaîne entre guillemets est lu comme une portée : écrire `` `: ``.
- PS 5.1 a besoin de TLS 1.2 et du BOM UTF-8. `Rfc2898DeriveBytes` avec SHA256 nécessite .NET 4.7.2+ (Windows 10 1803+).
- **Vérification** : `python3 dev/pscheck.py outil/fsociety.ps1` contrôle parenthèses et accolades, chaînes non fermées (guillemets typographiques compris), collisions de casse par fonction, fonctions non définies et variables automatiques. Les collisions `BW`/`bw` et `Vis`/`vis` qu'il signale sont normales (`$script:` explicite). **Aucun PowerShell n'était disponible dans l'environnement, rien n'a été exécuté pour de vrai.**

## 5. Outils de développement (`dev/`)

- `mkmask.py` : régénère `mask.txt` (logo). Arguments : espacement et flou ; la v3 utilise `python3 mkmask.py 12 6`. Police : Inter Black.
- `madeby.txt` : « made by CLM » en figlet slant (`pyfiglet`, police `slant`).
- `mask2.txt` / `mkmask2.py` : ancienne version géante et contourée du « made by » (abandonnée, trop grande).
- `engine.py` : même algorithme de logo que le script (pour la vidéo).
- `render4.py` : génère la vidéo de démo (1920×1080, 30 i/s, environ 60 s) en rejouant la même mise en page. Il faut Pillow, ffmpeg, la police JetBrains Mono et la police DejaVu. À lancer depuis `dev/` avec `python3 render4.py`, ce qui produit `fsociety-demo.mp4`. Les données affichées dans la vidéo sont fictives, et ce n'est **pas une capture Windows**.
- `pscheck.py` : vérificateur de syntaxe maison (voir la section 4).

Une fois un masque modifié, il faut le recopier dans `$MaskSrc` ou `$MadeByArt` du script (une ligne `'...'` par rangée).

## 6. Historique

- v1 : logo ANSI Shadow, pluie verte (abandonnée).
- v2 : copie de la vidéo de référence, logo en `$` à coulures, « made by Elliot » → « made by CLM », plein écran, .zip + installateur.
- v3 : « made by » et logo réduits, F11 et redimensionnement sans bug, 33 outils Network/OSINT complets, chiffrement AES-256, chiffrements classiques.
- Correctif v3 : 8 apostrophes typographiques remplacées. **Le prochain lancement sur le PC de l'utilisateur doit confirmer que le script démarre.**

## 20. Décembre 2026 : connexion plus robuste + anonymat (aucune IP nulle part)

Choix de l'utilisateur : **anonyme / intraçable**. On ne garde et n'affiche AUCUNE IP, ni celle
de l'admin, ni celle des clients. (Une 1re version affichait l'IP des clients ; retirée à sa
demande — le serveur reçoit toujours l'IP au niveau réseau, mais le logiciel n'en garde rien.)

- **Connexion** : `licence._adresses()` ajoute `127.0.0.1:<port>` en dernier recours → panel et
  outil sur LE MÊME PC se connectent sans découverte Wi-Fi ni pare-feu. Sur deux PC : même Wi-Fi
  (découverte UDP) ou adresse tapée [A].
- **International sans montrer l'IP = tunnel Cloudflare** (choix de l'utilisateur). `licence._url()`
  accepte maintenant `http(s)://domaine` (tunnel/VPS) en plus de `ip:port`/`ip` ; `_poster` l'utilise.
  Côté panel, `adresses()` met l'adresse publique **en premier** (les clients à distance l'essaient
  avant les IP locales) et garde les URL `https://` intactes ; Réglages [2] accepte l'URL du tunnel.
  `admin/tunnel_cloudflare.bat` (télécharge cloudflared, `cloudflared tunnel --url http://localhost:8765`)
  + `admin/LISEZMOI_TUNNEL.txt` (dans le zip admin). L'URL `trycloudflare.com` gratuite change au
  redémarrage (refaire « Préparer les zips ») ; adresse fixe = tunnel nommé (compte CF + domaine) ou VPS.
  « Crypter / trafiquer » une IP n'existe pas : on passe par un intermédiaire, c'est tout.
- **Aucune IP stockée** : `demande()` ne prend pas d'IP ; la base (`licences.json`) ne contient
  ni IP ni nom de PC (seulement une empreinte anonyme du PC pour lier la clé à une machine).
- **Masquer l'adresse du panel à l'écran** : `reglages["masquer_ip"]` (défaut **oui**).
  `_sans_ip()` → « ••••:8765 » ; `Panel._adr_aff()` masque l'en-tête et « Préparer les zips »
  (les zips contiennent quand même la VRAIE adresse, sinon les clients ne pourraient pas se
  connecter). Réglages [4] bascule oui/non ; « nouvelles clés » passe en [5].
- Tests : `test_licences.py` 50/50 (la base ne garde ni IP ni nom de PC).
- **Panel X4LT seul** (demande utilisateur) : `PRODUITS = [("x4lt","X4LT")]` ; `_choisir_produit()`
  n'affiche plus le choix d'outil quand il n'y a qu'une marque (création directe). fsociety retiré
  de l'en-tête et du docstring du panel (MARQUES garde les 2 → d'anciennes licences s'afficheraient).

## 19. Décembre 2026 : l'outil client en `.exe` (PyInstaller, cacher le code)

**But** : par défaut l'outil est en Python ; quelqu'un qui sait lire le code peut enlever le
contrôle de licence. Le `.exe` cache le code et décourage la grande majorité (un expert peut
toujours y arriver — aucun logiciel installé sur un PC tiers n'est incrackable).

- `chemins.py` (nouveau) : `gele()` = `sys.frozen` ; `ressource(base_py, …)` → `_MEIPASS` en
  gelé, sinon le dossier du module (comportement dev **identique** à avant) ; `a_cote(base_py, …)`
  → le dossier du `.exe` en gelé, sinon le dossier du module. Chaque module passe SON dossier.
  Fichiers EMBARQUÉS (lecture seule) via `ressource` : `marque.json` (marque.py), `logo_*.bin`
  (logo.py), `pirate_*.bin` (pirate.py), et le `fsociety.py`/`X4LT.py` lit son nom de script via
  `chemins.gele()`. Fichier GARDÉ À CÔTÉ via `a_cote` : `config_licence.json` (licence.py) —
  pour que le panel « Préparer les zips » puisse encore changer l'adresse **sans refaire l'exe**.
- `dev/construire_exe.py` : un seul `.exe` (`PyInstaller --onefile --console`, `--add-data` pour
  marque.json, les `.bin`, les dossiers marque/optimiseur/site, `--icon` le `.ico`). **Neutre, sans
  nom de marque écrit en dur** : `trouver_source()` déduit la marque du dossier qui contient son
  propre `.ps1` (donc le même fichier passe la vérification anti-« fsoc » du zip X4LT). Copie
  `config_licence.json` à côté de l'exe et écrit `lancer_<nom>.bat` (plein écran `wt.exe -F`).
- `dev/construire_exe.bat` + `dev/LISEZMOI_EXE.txt` : installent PyInstaller au besoin et lancent
  le build sur Windows. `construire_zips.py` met ces 3 fichiers **à l'identique** (neutres) dans
  `faire_un_exe/` des deux zips clients → l'admin double-clique sur `construire_exe.bat` sur
  Windows pour obtenir `X4LT.exe` + `config_licence.json` + `lancer_X4LT.bat` à envoyer ensemble.
- Caveats (dans LISEZMOI_EXE.txt) : build **sur Windows** ; SmartScreen (non signé) → « Exécuter
  quand même » ; antivirus parfois méfiant des exe PyInstaller (fausse alerte) → `--dossier` ou
  exception ; démarrage onefile un peu plus lent. Le `.ps1` reste sans contrôle de licence.
- Validé ici (venv py3.12 + PyInstaller 6.22) : zips OK (vérif passe), exe X4LT construit via le
  builder du zip, toutes les ressources embarquées, démarre sur l'écran ACTIVATION sans erreur ;
  `test_licences.py` 50/50 (chemins.py n'a rien cassé en mode dev).

## 18. Décembre 2026 : pass, coupure en direct, compteur hors ligne, œil 60 i/s, zips propres

**Licences (licence.py / admin/panel.py)**
- Jeton v2 : `{"v":2, cle, marque, pc, fin (0 = vie), duree (s, 0 = vie), emis, hl, panels}`.
  `hl` = limite hors ligne = émission + « Délai hors ligne » du panel (24 h par défaut, 10 min–30 j,
  Réglages [3]). `etat_local()` → `"hors_ligne"` passé `hl`, `"horloge"` si l'heure du PC recule
  de plus de 10 min (on retient l'heure max vue : champ `horloge` de licence.json). Ancien jeton
  v1 (sans `hl`) → doit revoir le panel une fois.
- `nom_pass(duree)` : Pass à vie / Pass 24 heures / Pass N jours / Pass 1 an / Pass N heures.
  `statut_texte()` : « Pass 7 jours · reste 6 j 23:59:12 [· hors ligne : coupure dans 23:59:27] »,
  affiché EN DIRECT à droite de la saisie du menu animé (fsociety.py `_image_menu`).
- Suivi : `INTERVALLE_SUIVI = 15` s ; le fil vérifie aussi chaque seconde la fin du pass et `hl`
  (`surveiller_local`). Coupure → `licence.ETAT["bloquee"]` : `_choix_anime` rend la main tout de
  suite, le multitool (`_executer_sous_licence` : Popen + attente 1 s) est arrêté (il n'écrit que
  des fichiers neufs). « inconnue » pendant le suivi = « supprimée par l'admin ». La raison est
  gardée (`coupee` dans licence.json) → montrée sur l'écran d'activation à la relance.
- Refus SIGNÉS : le panel joint `preuve` = jeton {cle, pc, erreur, t} ; le client n'efface son
  jeton que si la preuve est valable, pour SA clé et SON PC, et récente (15 min). Un faux panel
  sur le réseau ne peut donc couper personne (refus non signé = traité comme « hors ligne »).
- Compteur à zéro au lancement → écran RECONNEXION ([Entrée] réessayer, [A] adresse, 0 quitter).
- Panel : liste avec colonnes pass / reste / coupé hors ligne dans (`hl_fin` = l'heure écrite dans
  le dernier jeton) ; [S] supprimer dans « En direct » ; limite 240 requêtes/min/IP ; licence
  « Activer CE PC » sans compteur (`hl` 10 ans). Prolonger ajoute aussi à `duree` (nom du pass).
- Plus de lanceurs à part pour le multitool (installer.bat / lancer.bat supprimés) : il ne
  s'ouvre que depuis le menu (entrée 9). Le .ps1 lui-même n'a PAS de contrôle de licence
  (PowerShell non testable ici) : quelqu'un qui le lance à la main dans PowerShell le contourne.
- Tests : scratchpad `test_licences.py` (50 cas) et `x4lt_test/e2e_coupure.py` (dans l'appli).

**Œil fenêtre (oeil_fenetre.py)** : IPS = 60 ; `Oeil._prepare()` précalcule tout ce qui ne
dépend pas du regard (rendu identique case par case, 3,4 → 2,0 ms) ; `_dessiner` ne retouche que
les lignes changées et seulement les couleurs présentes, sans espaces de tête (coords) ; textes
du bas posés seulement s'ils changent (HUD 10 fois/s) ; lissage selon le temps écoulé (même
vitesse à 30 ou 60 i/s) ; cadence fixe ; Windows : `timeBeginPeriod(1)` pendant l'animation
(sinon minuterie à 15,6 ms → plafond ~30 i/s). Mesuré ici (Xeon 2,3 GHz, Xvfb) : 28 → ~44 i/s
souris en mouvement permanent.

**Zips** : jeu de Black Jack, stratégie, entraîneur, IA (ia.py, Modelfile, lancer_ia.bat),
académie, apercu.bat, mots_glitch.py, logo_glace.rgb supprimés du dépôt ; ~1600 lignes mortes
retirées d'interface.py. `construire_zips.py` passe AUSSI le code Python en X4LT (noms,
`FSOC`→`X4LT`, coffre `.x4lt` / `X4LTV1`, multitool `X4LT1`), génère un marque.py X4LT seul, et
REFUSE un zip qui contient « blackjack / clearjack / croupier / ollama » (les deux) ou « fsoc /
Mr. Robot » (X4LT), ou du Python qui ne compile pas.

## 17. Deux marques : fsociety et X4LT (même code)

- `marque.py` lit `marque.json` (à côté) : `{"id": "fsociety"}` ou `{"id": "x4lt"}` ; sans fichier → fsociety.
  Donne `NOM`, `ID`, le dossier de données (`%LOCALAPPDATA%\fsociety` ou `\X4LT`), le préfixe des clés
  (`FSOC` / `X4LT`), le fichier du logo. `fsociety.py` utilise `NOM` partout où le nom s'affiche.
- X4LT : logo `logo_x4lt.bin` (lettres bulles, le X en rouge), polices `SANG_X4LT` / `SLANT_X4LT` dans `logo.py`,
  le **pirate** (`pirate.py` + `pirate_x4lt.bin`, en braille 2×4 points, œil rouge qui pulse) à gauche du logo
  du menu si la fenêtre fait ≥ 110 colonnes. Tout est généré par `dev/mkmarque_x4lt.py` depuis
  `dev/x4lt_source.jpg` (aussi `dev/mask_x4lt.txt` pour le .ps1 et `x4lt.ico`).
- `dev/construire_zips.py SORTIE CLE_PRIVEE` fabrique `fsociety.zip`, `X4LT.zip` (fichiers renommés :
  `X4LT.py`, `lancer_X4LT.bat`, dossier `X4LT/` avec `X4LT.ps1` dont le masque du logo est remplacé, site
  avec le pirate ; « fsociety » → « X4LT » dans les .ps1/.bat/.txt/.html) et `X4LT_panel_admin.zip`.
  Même périmètre légal dans les deux marques (aucune recherche de personnes).

## 16. Licences signées + panel admin connecté

- `ed25519_pur.py` : Ed25519 en Python pur (RFC 8032, testé sur le vecteur officiel et croisé avec `cryptography`).
- `licence.py` (client) : clés `PREFIXE-XXXXX-XXXXX-XXXXX-CCCC` (75 bits + contrôle). Activation = POST
  `/api/activer` au panel {clé, empreinte anonyme du PC (SHA-256 du MachineGuid), version, marque} → jeton signé
  {clé, marque, pc, fin, panels} gardé dans `<dossier>\licence.json`. Vérifié hors ligne avec la clé publique de
  `config_licence.json`. Suivi toutes les 90 s (`/api/verifier`) : bloquée/expirée/autre PC → jeton effacé,
  `licence_coupee()` arrête le menu. Panel éteint → marche jusqu'à la date de fin.
- Le panel est trouvé : adresse saisie (touche A ou `CLÉ@adresse`), adresses de `licence.json` / du jeton /
  de `config_licence.json`, puis diffusion UDP `X4LT?PANEL` sur le port+1 (même Wi-Fi).
- `admin/panel.py` : base `donnees/licences.json`, clé privée `donnees/cle_privee.txt` (JAMAIS dans git :
  `.gitignore`), ThreadingHTTPServer 0.0.0.0:8765 + réponse UDP 8766, 40 requêtes/min/IP, corps ≤ 4 Ko, aucun
  journal ni IP stockée. Menu : créer (durée qui démarre à l'activation), liste, en direct, bloquer, prolonger,
  libérer le PC, supprimer, activer ce PC, préparer les zips (met clé publique + adresses dans les zips clients),
  réglages. `--serveur-seul` pour les tests (`X4LT_PANEL_DONNEES` = autre dossier de données).
- Les anciennes clés `FSOC-XXXXX-XXXXX-CCCC` (falsifiables) ne sont plus acceptées.

## 15. L'œil dans SA fenêtre (style « fenêtre », par défaut)

- `oeil_fenetre.py` (tkinter, livré avec Python) : fenêtre plein écran, ~168 colonnes de petits glyphes presque
  carrés (police mesurée pour que la case ≈ largeur/168, hauteur = 1,24 × largeur), comme « Eye - Crimson ».
- Globe 3D : normale de sphère tournée par (yaw, pitch) vers le curseur (`winfo_pointerxy`, même hors fenêtre),
  iris en texture polaire (rayons rouges, couronne, bande blanche), limbe noir, sclère tramée éclairée,
  reflets, paupières (ouverture 0,88), clignements, menace (pupille qui se rétracte, [CLOSE]), parasites RVB,
  pluie qui dévoile l'œil, ENTRÉE = la pupille avale l'écran. ~15–18 ms par image à 1920×1080.
- Rendu : chaque case = code (glyphe × couleur) ; une ligne = 1 objet texte du Canvas PAR couleur, découpé avec
  `str.translate`, mis à jour seulement s'il change.
- `interface.accueil_fenetre()` : pluie + « made by CLM » dans le terminal (`_intro_pluie(sans_oeil=True)`), puis
  la fenêtre, puis on rend le clavier à la console. Pas de tkinter / pas d'écran → l'œil « encre » du terminal.

## 14. Œil « encre » (par défaut) : l'œil de la vidéo TikTok de référence

- Style choisi dans Thème (menu 10, choix 9 « encre » / 10 « réaliste »), rangé dans `%LOCALAPPDATA%\fsociety\oeil.txt`.
  `appliquer_theme` pose `ui.OEIL["rendu"]` (= `STYLE_OEIL`) et `ui.OEIL["encre"]` (couleur des rayons, clé `encre`
  de chaque thème). Black Jack n'est pas concerné (sans `rendu`, l'œil v2 reste).
- `interface._dessiner_oeil` aiguille vers `_dessiner_oeil_encre` ; `_oeil_geo` vers `_encre_geo` (amande ≈ 1,8:1,
  `Wx = 3,7·Hy`, iris `Ri = 1,42·Hy` donc COUPÉ par les paupières, pupille 0,43 de l'iris).
- Rendu case par case, en glyphes lourds : blanc `$`, rayons rouges `&8B`, coins `MW`, reflets `@M&#W` tramés.
  Iris : 9 grands pétales rouges + fins rayons (sinus irréguliers), bande blanche extérieure, anneau sombre (limbe).
  Contour noir autour de l'amande (bord des paupières, cils). « Lueur » : fond = couleur × 0,16 (`OEIL["encre_fond"]`).
- Peau (`_peau_encre`) calculée UNE fois par (taille, graine, couleurs) : bruit lisse (3 échelles), éclats blancs/rouges
  (plus nombreux en bas à gauche), vignette ; ses cases n'ont PAS de fond → la pluie d'ambiance passe dessus
  (`_ambiance`). Lignes du slogan et de l'invite vidées.
- Parasites `_glitch_encre` : bandes décalées avec dédoublement RVB (franges cyan / rouges, couleurs retrouvées via
  `_RGB_TXT`), traits horizontaux ; une fois sur 3 « fort ». Aussi pendant le frisson (pupille minuscule).
- Suivi de la souris (`interface._souris`, Windows seulement, ctypes : `GetCursorPos` + rectangle de la fenêtre
  racine de la console, sinon l'écran) : pendant l'attente le regard suit le curseur, puis reprend ses micro-saccades
  6 s après le dernier mouvement. Rien n'est enregistré. Cache des yeux au pas de 0,5 case.
- Coût : ~2–3 ms par image à 120×30, ~8–16 ms à 212×54 (la peau : ~10–30 ms, une seule fois).

## 13. Clé d'activation (au démarrage) — remplacée par le § 16

- `licence.py` : clés hors ligne `FSOC-XXXXX-XXXXX-CCCC` (CCCC = somme de contrôle SHA-256 des 2 premiers blocs,
  alphabet 32 car. sans I/O/0/1). `generer()`, `valide()`, `lire()`, `sauver()` ; stockée dans
  `%LOCALAPPDATA%\fsociety\licence.txt`. Vérifiable sans serveur.
- `ecran_licence()` (fsociety.py), appelé dans `main()` entre l'œil et le menu : si déjà activé → passe direct.
  Sinon, écran stylé (logo + cadre ACTIVATION) qui affiche une clé proposée ; **taper O** l'utilise, ou **coller** une
  clé valide. Une ligne vide ne fait rien (robuste : évite qu'une touche de l'œil « glisse » et active toute seule).
  Vide le tampon clavier (msvcrt / termios) à l'entrée. Demandée une seule fois. Black Jack n'est pas concerné.

## 12. Plein écran dès le lancement

- `lancer_fsociety.bat` : si Windows Terminal (`wt.exe`) est installé, il se relance dedans **en plein écran**
  (`start "" wt.exe -F --title "fsociety" -d "%~dp0." cmd /c "%~nx0" plein`, puis `exit /b`) ; l'argument `plein`
  évite la boucle. F11 revient en fenêtre. Même méthode que `fsociety/lancer.bat`.
- Console classique (pas de WT) : `ui.PLEIN_ECRAN = True` (fsociety.py) → `agrandir_fenetre` maximise puis envoie
  Alt+Entrée, SEULEMENT pour une vraie `ConsoleWindowClass` visible. Jamais de changement de taille du buffer.

## 11. Le site dans l'outil (menu 12)

- `assistant-local/site/index.html` : la vitrine 3D (WebGL, Three.js r128 inclus dans `site/three.min.js`, licence MIT
  dans `site/LICENSE-three.txt`) : marche hors ligne (seules les polices Google manquent, polices système à la place).
- Menu **12 · Site fsociety** (`ouvrir_site` dans fsociety.py) : `os.startfile` sous Windows, `webbrowser.open` ailleurs ;
  si ça échoue, le chemin du fichier est affiché. Le menu passe à 13 entrées : 2 colonnes de `ceil(n/2)` lignes.
- La même page est publiée en Artifact claude.ai (voir `site/LISEZMOI.md` pour republier).

## 10. Outil 21 muscle : « Sherlock » (recherche de pseudo)

- `$UsernameSites` passe de 24 a 64 sites publics (meme format : nom, URL `{0}`, methode s/j/n/b:texte/r).
  Reste base sur le PSEUDO (jamais nom/email -> identite). Sites bot-bloques (Instagram, TikTok, Snapchat, X,
  YouTube, Facebook) restent en liens « a verifier a la main ».
- `Confirm-OsintEthique` (flag `$script:OsintAccepte`, une fois par session) : charte affichee avant
  `Invoke-UsernameSearch`, a accepter par « OUI ». Rappelle : pages publiques seulement, tes pseudos ou avec
  accord, RGPD/harcelement. Echap ou autre reponse = annule.
- Non executable sous Linux : pscheck.py seulement.

## 9. Outil 34 : Recon complète (OSINT)

- `Invoke-ReconComplete` (dans fsociety.ps1, panneau OSINT, menu 9 > outil 34) : sur UN domaine/site, enchaîne
  automatiquement DNS (A/AAAA/MX/NS/TXT via Resolve-Doh), géoloc de l'IP (ipwho.is), RDAP (âge + registrar + DNSSEC),
  certificat HTTPS, note des en-têtes de sécurité, sous-domaines (crt.sh, 20 affichés) et archives Wayback.
- Chaque bloc est en try/catch (un service en panne n'arrête pas le reste). Réutilise les helpers existants
  (Resolve-Doh, Get-Json, Get-Web, Get-CleanHost, Write-KV/Title/Good/Bad/Note, Show-Busy, Clear-Progress).
- **Cadré sites/entreprises** (infos publiques), pas de recherche de personnes. Non exécutable sous Linux :
  vérifié avec `dev/pscheck.py` seulement, jamais lancé pour de vrai.

## 7. Prochaines étapes possibles

- Attendre le retour du premier vrai lancement de la v3 corrigée et traiter les erreurs éventuelles (demander une capture avec le numéro de ligne).
- Vérifier sur PC : la fluidité des glitchs sous PowerShell 5.1 en très grand écran, F11 dans la console classique, et les services en ligne (XposedOrNot, crt.sh, ipwho.is, RDAP).
- Idées d'ajout (à valider avec l'utilisateur) : export des résultats d'un outil en .txt, historique des recherches, thème de couleurs configurable.
- Garder les règles : sources publiques pour l'OSINT ; scanners réservés aux appareils et réseaux de l'utilisateur (avec autorisation).

## 8. Le menu fsociety (Python) et l'intégration

- **fsociety est la marque de tout l'outil.** Le menu Python (`assistant-local/fsociety.py`, ex-ClearJack, lancé par
  `lancer_fsociety.bat`) regroupe : diagnostic, nettoyage, booster, matériel, mode performances, démarrage, coffre,
  outils recommandés, **9 · Network & OSINT** (ce script PowerShell) et **10 · Thème**.
- Démarrage (dans le style de l'intro de ce script) : `interface._accueil_oeil(..., pluie=True, signature=MADE_BY)`.
  1. **Pluie** rouge et blanche (`interface._Pluie` : chaque goutte allume sa case, la case s'éteint en 5 niveaux
     tête blanche → rose → rouge → sombre ; couleurs = `OEIL["pluie"]`, celles de `$Palettes.rouge.Rain`).
  2. **« made by CLM »** (le même art slant, `MADE_BY` dans fsociety.py) se dessine là où passent les gouttes,
     la pluie pâlit derrière, il clignote blanc/sombre, puis **fond en gouttes**.
  3. Une vague de gouttes **peint l'œil** : chaque tête de goutte qui passe sur une case la dévoile, le reste se
     « décode », et la pluie s'arrête autour de l'œil (`_intro_pluie`). L'œil se réveille (un clignement, `_oeil_reveil`).
  4. Slogan décodé, frisson de l'iris, attente avec une **pluie légère** derrière l'œil (`_ambiance`, l'œil est mis en
     cache) et des glitchs rouge/blanc. ENTRÉE → plongée dans la pupille → « B I E N V E N U E   S U R » tapé → menu.
  L'œil (v2, `interface._dessiner_oeil`) : tampon de sous-pixels, **bords lissés** (pupille, limbe, paupières),
  iris détaillé (fibres sur 2 couches, collerette en zigzag, cryptes, sillons, anneau limbique, éclairé par en bas),
  **reflet de fenêtre** avec sa croisée + reflet secondaire + liseré lumineux, globe ombré en sphère, ombre de la
  paupière, larme brillante, paupières avec **pli** et **cils** courbés. En attente : **micro-saccades** et pupille qui
  **respire** (yeux mis en cache par ouverture/regard/pupille).
  En thème rouge l'œil est **blanc injecté de sang, iris rouge strié de blanc**. Réglages : le dict `interface.OEIL`
  (`sang`, `fibres`, `glitch`, `pluie`, `signature`, couleurs), rempli par `appliquer_theme()` de fsociety.py.
  Coût mesuré : 2 à 6 ms de calcul par image à 25 i/s, ~0,7 Mo/s en 120×30 (comme la pluie de ce script).
- Logo : `logo.py` dessine « fsociety » en **demi-blocs** (2 pixels par cellule) à partir de `logo_fsociety.bin`
  (carte en niveaux de gris, bords lissés, générée par `dev/mklogo_hub.py` : Inter Black, mêmes lettres bulles que
  `mask.txt`, espacement 12, flou 6). `logo.LogoAnime` précalcule : **éclairage en relief** (pente du masque flouté,
  lumière en haut à gauche, reflet brillant), **extrusion 3D** sombre vers le bas à droite, **halo** du « f ».
  Animation : entrée (`DUREE_ENTREE` = 2,6 s : lignes qui s'assemblent en glitch → flash blanc → reflet qui balaie →
  le sang se met à couler), puis au repos : coulures qui respirent, **gouttes qui se détachent et tombent**,
  battement du « f » (toutes les 3,6 s), reflet toutes les 7 s, glitch rare.
- **Style du logo** (écran Thème, 6/7/8 ; rangé dans `%LOCALAPPDATA%\fsociety\logo.txt`) :
  `dollar` (défaut) = le gros logo **en caractères** : intérieur en `$` (comme ce script), bords choisis par leur
  forme en 2×4 parmi des symboles (`/ \ ( ) [ ] _ - = " ' , .`, jamais de lettres), couleurs du relief sans lissage
  (`LogoAnime.cellules_car`) ; `sang` = police figlet **bloody** pré-calculée (`logo.SANG`, 62×10, blanc → rouge vers le
  bas, le sang « coule », `FigletAnime`) ; `blocs` = demi-blocs en relief. En-tête des autres écrans : police **slant**
  (`logo.SLANT`, comme « made by CLM »), lettres blanches et « f » rouge (sauf style `blocs`).
- **Menu principal animé** (`_choix_anime` dans fsociety.py) : écran fixe, rendu différentiel (`ui._emettre`),
  saisie non bloquante (`ui._Clavier.evenements`) dessinée par nous ; le logo prend la place libre (≈100 colonnes en
  120×30) et le menu passe sur **2 colonnes** (avec descriptions dès 112 colonnes, titres seuls dès 72).
  1re fois : animation d'entrée complète ; au retour d'un écran : seul le cadre se redessine. Repli : `_menu_statique`.
  Les autres écrans gardent un petit logo fixe (6 lignes, `logo.lignes`).
- **Optimiseur (mode jeu)** (menu 11, dossier `assistant-local/optimiseur/`, scripts de l'utilisateur) :
  `fermer.ps1` (voir / fermer les fenêtres puis, au choix, les programmes en arrière-plan ; jamais Windows, la
  console, **python** (fsociety lui-même), Defender ni les **antivirus tiers** courants, liste `$protegesWindows`
  + `Test-Protege`, motifs `-like`) et `optimiseur.bat` (en admin : désactive DiagTrack, SysMain, Fax, XblGameSave,
  MapsBroker avec sauvegarde dans `%USERPROFILE%\optimiseur_backup.txt`, restauration). fsociety.py lance
  `fermer.ps1` dans la même fenêtre (options 1-2) et `optimiseur.bat services|tout|restaurer` en administrateur via
  `Start-Process -Verb RunAs` (la demande UAC normale de Windows). Les deux fichiers restent en ASCII + CRLF.
- **Coffre** (menu 7, `coffre.py`) : écrit des **`.fsoc`** (signature interne `FSOCV1` ; format maison avec la
  bibliothèque standard : PBKDF2-SHA256 300 000 tours, flux SHA256 en compteur, HMAC-SHA256) et ouvre encore les
  anciens `.bjv` (`BJVLT1`). Ce n'est PAS le format du Crypter de ce script (`FSOC1`, AES-256-CBC) : même extension,
  mais chaque outil reconnaît le fichier de l'autre et dit où le déchiffrer (`Unprotect-Data` détecte `FSOCV1`).
- Lancement du script PowerShell depuis le menu : même fenêtre, `pwsh` (sinon `powershell`)
  `-NoProfile -ExecutionPolicy Bypass -File … -NoFullscreen -Palette <thème>`, puis `-SkipIntro` dès le 2e lancement.
  Au retour (`00`), la console est remise en état (couleurs, curseur, titre, tampon clavier).

### Thèmes communs (rouge, glace, matrix, blanc, violet)
- Dans ce script : la table `$Palettes` (en haut) donne pour chaque thème `A` (couleur principale, ex-rouge),
  `A2`, `AD`, `Drip` (6 teintes des coulures) et `Rain` (5 teintes de la pluie). `$Theme.Red/Red2/RedDim/SelBg` en découlent.
  Les noms des clés `Red*` sont gardés pour ne rien toucher au reste du script.
- Choix du thème : `-Palette nom`, sinon `%LOCALAPPDATA%\fsociety\theme.txt` (écrit par le menu Python), sinon `rouge`.
- `$Theme.SelFg` : texte de la ligne sélectionnée, sombre si la couleur principale est claire (glace, matrix, blanc).
- `$Theme.Bad` : les ✘ de `Write-Bad` restent rouges dans tous les thèmes.
- Dans `fsociety.py` : `THEMES` + `ORDRE_THEMES` + `appliquer_theme()` (recolore aussi `ui.OR/CYAN/TEXTE/DISCRET/FOND/BASE`,
  l'iris et le style de l'œil). Thème par défaut : `rouge`.
- Pour ajouter un thème : une entrée dans `$Palettes` (ici) ET dans `THEMES` + `ORDRE_THEMES` (fsociety.py), avec le même nom.
- Toujours pas de PowerShell dans l'environnement de développement : vérifier avec `dev/pscheck.py`.

## 21. Licences HORS LIGNE (refonte — plus aucun serveur)

Avant : clé courte vérifiée en ligne par un panel (serveur HTTP + tunnel). **Supprimé.**
Maintenant la **clé EST la licence** : un jeton signé Ed25519 `préfixe.corps.signature`
(~210 caractères, collable) qui contient `{v,id,marque,duree,fin,emis}`. Le client la
vérifie **en local** avec la clé publique embarquée (`config_licence.json`), sans réseau.

- `licence.py` (client) : `fabriquer_cle()` (admin), `_jeton_de_cle()`, `activer()` (vérif
  locale → écrit `{jeton,pc,horloge}`), `etat_local()` (signature + marque + PC + fin +
  horloge reculée). Plus de `_poster/_demande/decouvrir_panel/verifier_en_ligne/_adresses`.
  `demarrer_suivi()` = surveille juste la fin du pass et l'horloge, en local.
- `admin/panel.py` : réécrit. Plus de `Serveur`/HTTP/découverte Wi-Fi/en-ligne/bloquer/
  prolonger/libérer/tunnel. Menu : 1 Créer, 2 Liste, 3 Revoir/renvoyer, 4 Supprimer(liste),
  5 Préparer les zips (grave la clé PUBLIQUE), 6 Activer CE PC, 7 Nouvelle paire de clés.
  Le pass démarre à la **création** (`fin = emis + durée`, 0 = à vie).
- Conséquence assumée : **on ne peut pas couper une clé avant sa date de fin** (zéro serveur).
  → pass courts + recréer à chaque renouvellement. « Supprimer » n'enlève que la ligne du panel.
- `config_licence.json` (dépôt) = clé publique ; doit correspondre à la clé privée admin
  (`scratchpad/secret_admin/cle_privee.txt`). Déjà le cas → l'.exe vérifie les clés d'emblée.
- Retiré : `admin/tunnel_cloudflare.bat`, `admin/LISEZMOI_TUNNEL.txt`. `LISEZMOI_ADMIN.txt` réécrit.
- Tests : `scratchpad/test_offline.py` (14/14), dont clé forgée / modifiée à la main / expirée refusées.
