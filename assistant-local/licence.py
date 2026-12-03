"""Clé d'activation de fsociety — hors ligne, vérifiable sans serveur.

Une clé valide a la forme  FSOC-XXXXX-XXXXX-CCCC  : les deux premiers blocs sont
tirés au hasard, le dernier (CCCC) est une somme de contrôle des précédents. Du
coup fsociety peut vérifier n'importe quelle clé bien formée toute seule, sans
Internet. La clé activée est gardée dans %LOCALAPPDATA%\\fsociety\\licence.txt :
elle n'est demandée qu'une seule fois.
"""
import hashlib
import os
import secrets

ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # 32 caractères, sans I, O, 0, 1 (pas de confusion)
_SEL = b"fsociety::made by CLM::v1"


def _fichier():
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "fsociety", "licence.txt")


def _checksum(coeur):
    h = hashlib.sha256(_SEL + coeur.encode("ascii")).digest()
    return "".join(ALPHA[b % 32] for b in h[:4])


def generer():
    """Une clé valide, tirée au hasard (aléa cryptographique)."""
    coeur = "".join(secrets.choice(ALPHA) for _ in range(10))
    return "FSOC-" + coeur[:5] + "-" + coeur[5:] + "-" + _checksum(coeur)


def normaliser(cle):
    """Enlève espaces et tirets, met en majuscules (tolère le copier-coller)."""
    return "".join((cle or "").upper().split()).replace("-", "").replace("_", "")


def valide(cle):
    c = normaliser(cle)
    if not c.startswith("FSOC"):
        return False
    corps = c[4:]
    if len(corps) != 14:
        return False
    coeur, chk = corps[:10], corps[10:]
    if any(ch not in ALPHA for ch in coeur + chk):
        return False
    return chk == _checksum(coeur)


def lire():
    """La clé enregistrée si elle est valide, sinon None."""
    try:
        with open(_fichier(), encoding="utf-8") as f:
            cle = f.read().strip()
    except OSError:
        return None
    return cle if valide(cle) else None


def sauver(cle):
    try:
        os.makedirs(os.path.dirname(_fichier()), exist_ok=True)
        with open(_fichier(), "w", encoding="utf-8") as f:
            f.write(normaliser_jolie(cle))
        return True
    except OSError:
        return False


def normaliser_jolie(cle):
    """Reformate en FSOC-XXXXX-XXXXX-CCCC pour l'affichage/enregistrement."""
    c = normaliser(cle)
    if len(c) == 18 and c.startswith("FSOC"):
        corps = c[4:]
        return "FSOC-" + corps[:5] + "-" + corps[5:10] + "-" + corps[10:]
    return c
