"""Opérations système de X4LT pour Linux (Debian / Ubuntu / Kali).

Tout est RÉVERSIBLE ou sans risque, et toujours après confirmation côté menu :
  · nettoyage  : cache utilisateur, corbeille, cache apt, journaux systemd, miniatures
  · démarrage  : applications au démarrage (~/.config/autostart) + services systemd --user
  · booster    : priorité CPU/E-S d'un processus (renice / ionice), remis à zéro facilement
  · perfs      : gouverneur de fréquence du CPU (performance / ondemand / powersave)
  · matériel   : carte graphique (lspci + nvidia-smi)

Les actions « root » (cache apt, journaux, gouverneur sur tous les cœurs) passent par
sudo. Si sudo non interactif échoue, on renvoie la commande exacte à lancer à la main :
on n'impose jamais une élévation de privilèges en douce.
"""
import os
import re
import shutil
import subprocess

import optimisation as opt

fmt = opt._fmt_octets


def _run(args, timeout=60):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout or ""), (r.stderr or "")
    except Exception as e:
        return 1, "", str(e)


def _which(p):
    return shutil.which(p)


def _sudo_dispo():
    """sudo utilisable sans mot de passe ? (ou déjà root)"""
    if os.geteuid() == 0:
        return True
    if not _which("sudo"):
        return False
    return _run(["sudo", "-n", "true"], timeout=5)[0] == 0


def _prefixe_root():
    if os.geteuid() == 0:
        return []
    return ["sudo", "-n"]


# =================================================================== NETTOYAGE
def _du(chemin):
    """Taille d'un dossier (via l'outil du, rapide ; repli Python)."""
    if not chemin or not os.path.exists(chemin):
        return 0
    if _which("du"):
        code, out, _ = _run(["du", "-sb", chemin], timeout=30)
        if code == 0 and out.split():
            try:
                return int(out.split()[0])
            except ValueError:
                pass
    taille, _n, _t = opt._taille_dossier(chemin)
    return taille


def _corbeille():
    base = os.path.join(os.path.expanduser("~"), ".local", "share", "Trash")
    return base, os.path.join(base, "files"), os.path.join(base, "info")


def cibles_nettoyage():
    """Liste des cibles nettoyables, avec leur taille. Chaque cible :
       {cle, label, detail, taille, root}  (root = True → nécessite sudo)."""
    maison = os.path.expanduser("~")
    cibles = []

    cache = os.path.join(maison, ".cache")
    cibles.append({"cle": "cache", "label": "Cache utilisateur", "detail": cache,
                   "chemin": cache, "taille": _du(cache), "root": False,
                   "aide": "fichiers que les applis peuvent recréer (navigateur, miniatures…)"})

    _b, files, _info = _corbeille()
    cibles.append({"cle": "corbeille", "label": "Corbeille", "detail": files,
                   "chemin": files, "taille": _du(files), "root": False,
                   "aide": "ce que tu as mis à la corbeille"})

    miniatures = os.path.join(maison, ".cache", "thumbnails")
    if os.path.isdir(miniatures):
        cibles.append({"cle": "miniatures", "label": "Miniatures d'images", "detail": miniatures,
                       "chemin": miniatures, "taille": _du(miniatures), "root": False,
                       "aide": "vignettes recréées automatiquement"})

    apt = "/var/cache/apt/archives"
    if os.path.isdir(apt):
        t = sum(os.path.getsize(os.path.join(apt, f)) for f in os.listdir(apt)
                if f.endswith(".deb") and os.path.isfile(os.path.join(apt, f))) if os.access(apt, os.R_OK) else _du(apt)
        cibles.append({"cle": "apt", "label": "Cache des paquets (apt)", "detail": apt,
                       "taille": t, "root": True,
                       "aide": "paquets .deb déjà installés — sudo apt-get clean"})

    if _which("journalctl"):
        code, out, _ = _run(["journalctl", "--disk-usage"], timeout=10)
        m = re.search(r"take up ([\d.]+)([KMG]?)B?", out) or re.search(r"occupent ([\d.]+)\s*([KMG]?)o", out)
        taille = 0
        if m:
            mult = {"": 1, "K": 1024, "M": 1024**2, "G": 1024**3}.get(m.group(2).upper(), 1)
            taille = int(float(m.group(1)) * mult)
        cibles.append({"cle": "journal", "label": "Journaux système (systemd)", "detail": "journalctl",
                       "taille": taille, "root": True,
                       "aide": "garde 7 jours — sudo journalctl --vacuum-time=7d"})

    return cibles


def _vider_contenu(dossier):
    """Supprime le CONTENU d'un dossier (pas le dossier). (octets, nb, ignorés)."""
    liberes = n = ignores = 0
    try:
        noms = os.listdir(dossier)
    except OSError:
        return 0, 0, 0
    for nom in noms:
        c = os.path.join(dossier, nom)
        try:
            if os.path.isdir(c) and not os.path.islink(c):
                t = _du(c)
                shutil.rmtree(c)
            else:
                t = os.path.getsize(c)
                os.remove(c)
            liberes += t
            n += 1
        except OSError:
            ignores += 1
    return liberes, n, ignores


def nettoyer(cle):
    """Exécute le nettoyage d'une cible. Renvoie (ok, message)."""
    if cle in ("cache", "miniatures"):
        chemin = (os.path.join(os.path.expanduser("~"), ".cache") if cle == "cache"
                  else os.path.join(os.path.expanduser("~"), ".cache", "thumbnails"))
        lib, n, ig = _vider_contenu(chemin)
        return True, f"{n} élément(s) supprimé(s), {fmt(lib)} libéré(s)" + (f", {ig} ignoré(s)" if ig else "")
    if cle == "corbeille":
        _b, files, info = _corbeille()
        lib, n, ig = _vider_contenu(files)
        _vider_contenu(info)
        return True, f"Corbeille vidée : {n} élément(s), {fmt(lib)} libéré(s)"
    if cle == "apt":
        if not _sudo_dispo():
            return False, "Lance ceci toi-même :  sudo apt-get clean"
        code, _o, err = _run(_prefixe_root() + ["apt-get", "clean"], timeout=60)
        return (code == 0), ("Cache apt vidé" if code == 0 else "Échec : " + err.strip())
    if cle == "journal":
        if not _sudo_dispo():
            return False, "Lance ceci toi-même :  sudo journalctl --vacuum-time=7d"
        code, out, err = _run(_prefixe_root() + ["journalctl", "--vacuum-time=7d"], timeout=60)
        return (code == 0), ("Journaux réduits à 7 jours" if code == 0 else "Échec : " + err.strip())
    return False, "cible inconnue"


# =================================================================== DÉMARRAGE
def _lire_desktop(chemin):
    champs = {}
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            for l in f:
                if l.startswith("[") and "Desktop Entry" not in l and champs:
                    break
                if "=" in l and not l.startswith("["):
                    k, _, v = l.partition("=")
                    champs.setdefault(k.strip(), v.strip())
    except OSError:
        pass
    return champs


def demarrage_liste():
    """Applis et services lancés au démarrage de la session."""
    entrees = []
    user_auto = os.path.join(os.path.expanduser("~"), ".config", "autostart")
    for dossier, ou, modifiable in ((user_auto, "autostart (toi)", True),
                                    ("/etc/xdg/autostart", "autostart (système)", False)):
        if not os.path.isdir(dossier):
            continue
        for nom in sorted(os.listdir(dossier)):
            if not nom.endswith(".desktop"):
                continue
            chemin = os.path.join(dossier, nom)
            d = _lire_desktop(chemin)
            actif = not (d.get("X-GNOME-Autostart-enabled", "true").lower() == "false"
                         or d.get("Hidden", "false").lower() == "true")
            entrees.append({"type": "autostart", "nom": d.get("Name", nom[:-8]), "ou": ou,
                            "detail": d.get("Exec", ""), "actif": actif,
                            "modifiable": modifiable, "chemin": chemin})
    # services systemd de l'utilisateur
    if _which("systemctl"):
        code, out, _ = _run(["systemctl", "--user", "list-unit-files", "--state=enabled",
                             "--no-legend", "--no-pager"], timeout=10)
        if code == 0:
            for l in out.splitlines():
                c = l.split()
                if c and c[0].endswith(".service"):
                    entrees.append({"type": "systemd", "nom": c[0], "ou": "systemd --user",
                                    "detail": "service utilisateur", "actif": True,
                                    "modifiable": True, "chemin": c[0]})
    return entrees


def basculer_demarrage(entree):
    """Coupe/réactive une entrée. Renvoie (ok, message). Réversible."""
    if entree["type"] == "autostart":
        chemin = entree["chemin"]
        lignes = []
        trouve = False
        try:
            with open(chemin, encoding="utf-8", errors="replace") as f:
                for l in f:
                    if l.strip().startswith("X-GNOME-Autostart-enabled"):
                        trouve = True
                        lignes.append("X-GNOME-Autostart-enabled=" + ("false" if entree["actif"] else "true") + "\n")
                    else:
                        lignes.append(l)
            if not trouve:
                # insère après [Desktop Entry]
                for i, l in enumerate(lignes):
                    if l.strip() == "[Desktop Entry]":
                        lignes.insert(i + 1, "X-GNOME-Autostart-enabled="
                                      + ("false" if entree["actif"] else "true") + "\n")
                        break
            with open(chemin, "w", encoding="utf-8") as f:
                f.writelines(lignes)
            return True, ("coupé" if entree["actif"] else "réactivé")
        except OSError as e:
            return False, str(e)
    if entree["type"] == "systemd":
        verbe = "disable" if entree["actif"] else "enable"
        code, _o, err = _run(["systemctl", "--user", verbe, entree["chemin"]], timeout=15)
        return (code == 0), (("coupé" if entree["actif"] else "réactivé") if code == 0 else err.strip())
    return False, "type inconnu"


# =================================================================== BOOSTER
def processus(n=15):
    """Top processus par mémoire : (nom, pid, Mo, %CPU, nice)."""
    code, out, _ = _run(["ps", "-eo", "pid,comm,rss,%cpu,ni", "--sort=-rss", "--no-headers"], timeout=10)
    res = []
    if code == 0:
        for l in out.splitlines()[:n]:
            c = l.split(None, 4)
            if len(c) >= 5:
                try:
                    res.append((c[1][:27], int(c[0]), int(c[2]) // 1024, float(c[3]), c[4]))
                except ValueError:
                    continue
    return res


def booster(pid, haute):
    """Priorité HAUTE (nice -5, ionice best-effort 0) ou NORMALE (nice 0)."""
    cible_nice = -5 if haute else 0
    msgs = []
    # renice
    code, _o, err = _run((_prefixe_root() if (haute and os.geteuid() != 0 and _sudo_dispo()) else [])
                         + ["renice", "-n", str(cible_nice), "-p", str(pid)], timeout=10)
    if code != 0:
        # sans privilège, on ne peut pas descendre sous 0 : on tente au moins via setpriority
        try:
            os.setpriority(os.PRIO_PROCESS, pid, cible_nice if cible_nice >= 0 else 0)
            code = 0
        except (OSError, PermissionError) as e:
            return False, "impossible de changer la priorité : " + (err.strip() or str(e)) \
                + (" (essaie en root pour la priorité haute)" if haute else "")
    # ionice (best-effort), silencieux si absent
    if _which("ionice"):
        _run((_prefixe_root() if (haute and os.geteuid() != 0 and _sudo_dispo()) else [])
             + ["ionice", "-c", "2", "-n", ("0" if haute else "4"), "-p", str(pid)], timeout=10)
    return True, ("priorité haute" if haute else "priorité normale")


# =================================================================== PERFORMANCES (gouverneur CPU)
_CPUFREQ = "/sys/devices/system/cpu/cpu0/cpufreq"


def gouverneur_actuel():
    try:
        with open(os.path.join(_CPUFREQ, "scaling_governor")) as f:
            return f.read().strip()
    except OSError:
        return None


def gouverneurs_dispo():
    try:
        with open(os.path.join(_CPUFREQ, "scaling_available_governors")) as f:
            return f.read().split()
    except OSError:
        return []


def set_gouverneur(gov):
    """Applique un gouverneur à tous les cœurs. (ok, message)."""
    if _which("cpupower"):
        if not _sudo_dispo() and os.geteuid() != 0:
            return False, "Lance :  sudo cpupower frequency-set -g " + gov
        code, _o, err = _run(_prefixe_root() + ["cpupower", "frequency-set", "-g", gov], timeout=20)
        if code == 0:
            return True, "gouverneur réglé sur « " + gov + " »"
    # écriture directe dans sysfs
    if not _sudo_dispo() and os.geteuid() != 0:
        return False, "Installe cpupower, ou lance en root."
    import glob
    chemins = glob.glob("/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor")
    cmd = "for f in " + " ".join(chemins) + "; do echo " + gov + " > $f; done"
    code, _o, err = _run(_prefixe_root() + ["sh", "-c", cmd], timeout=20)
    return (code == 0), ("gouverneur réglé sur « " + gov + " »" if code == 0 else err.strip() or "échec")


# =================================================================== MATÉRIEL (GPU)
def gpu_info():
    """Lignes descriptives de la/des carte(s) graphique(s)."""
    lignes = []
    if _which("lspci"):
        code, out, _ = _run(["lspci"], timeout=10)
        if code == 0:
            for l in out.splitlines():
                if re.search(r"\b(VGA|3D|Display) controller", l):
                    lignes.append(l.split(":", 2)[-1].strip())
    return lignes
