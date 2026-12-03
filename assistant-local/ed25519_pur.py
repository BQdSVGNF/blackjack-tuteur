"""Signatures Ed25519 en Python pur (RFC 8032), sans rien à installer.

Sert aux licences : le panel admin SIGNE avec sa clé privée, l'outil VÉRIFIE avec la
clé publique. Sans la clé privée, impossible de fabriquer une licence qui passe.
Implémentation de référence de la RFC 8032 (coordonnées étendues), testée sur ses
vecteurs officiels.
"""
import hashlib
import os

p = 2 ** 255 - 19
q = 2 ** 252 + 27742317777372353535851937790883648493       # ordre du groupe
d = -121665 * pow(121666, p - 2, p) % p
_SQRT_M1 = pow(2, (p - 1) // 4, p)


def _sha512(m):
    return hashlib.sha512(m).digest()


def _inv(x):
    return pow(x, p - 2, p)


def _add(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % p
    B = (P[1] + P[0]) * (Q[1] + Q[0]) % p
    C = 2 * P[3] * Q[3] * d % p
    D = 2 * P[2] * Q[2] % p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % p, G * H % p, F * G % p, E * H % p)


def _mul(s, P):
    Q = (0, 1, 1, 0)                                           # point neutre
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _add(P, P)
        s >>= 1
    return Q


def _egal(P, Q):
    if (P[0] * Q[2] - Q[0] * P[2]) % p != 0:
        return False
    return (P[1] * Q[2] - Q[1] * P[2]) % p == 0


def _recup_x(y, signe):
    if y >= p:
        return None
    x2 = (y * y - 1) * _inv(d * y * y + 1)
    if x2 == 0:
        return None if signe else 0
    x = pow(x2, (p + 3) // 8, p)
    if (x * x - x2) % p != 0:
        x = x * _SQRT_M1 % p
    if (x * x - x2) % p != 0:
        return None
    if (x & 1) != signe:
        x = p - x
    return x


_gy = 4 * _inv(5) % p
_gx = _recup_x(_gy, 0)
_G = (_gx, _gy, 1, _gx * _gy % p)


def _comprimer(P):
    zinv = _inv(P[2])
    x = P[0] * zinv % p
    y = P[1] * zinv % p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decomprimer(s):
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    signe = y >> 255
    y &= (1 << 255) - 1
    x = _recup_x(y, signe)
    if x is None:
        return None
    return (x, y, 1, x * y % p)


def _secret_expand(secret):
    if len(secret) != 32:
        raise ValueError("clé privée : 32 octets attendus")
    h = _sha512(secret)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def cle_publique(secret):
    """Clé publique (32 octets) à partir de la clé privée (32 octets)."""
    a, _ = _secret_expand(secret)
    return _comprimer(_mul(a, _G))


def nouvelle_cle():
    """(clé privée, clé publique) — aléa du système."""
    s = os.urandom(32)
    return s, cle_publique(s)


def signer(secret, msg):
    a, prefixe = _secret_expand(secret)
    A = _comprimer(_mul(a, _G))
    r = int.from_bytes(_sha512(prefixe + msg), "little") % q
    Rs = _comprimer(_mul(r, _G))
    h = int.from_bytes(_sha512(Rs + A + msg), "little") % q
    s = (r + h * a) % q
    return Rs + int.to_bytes(s, 32, "little")


def verifier(public, msg, signature):
    """True si la signature est bonne. Ne lève jamais d'exception."""
    try:
        if len(public) != 32 or len(signature) != 64:
            return False
        A = _decomprimer(public)
        if not A:
            return False
        Rs = signature[:32]
        R = _decomprimer(Rs)
        if not R:
            return False
        s = int.from_bytes(signature[32:], "little")
        if s >= q:
            return False
        h = int.from_bytes(_sha512(Rs + public + msg), "little") % q
        sB = _mul(s, _G)
        hA = _mul(h, A)
        return _egal(sB, _add(R, hA))
    except Exception:
        return False


if __name__ == "__main__":                                     # vecteur de test RFC 8032 (test 1)
    sk = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    pk = cle_publique(sk)
    sig = signer(sk, b"")
    assert pk.hex() == "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    assert sig.hex() == ("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555"
                         "fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
    assert verifier(pk, b"", sig) and not verifier(pk, b"x", sig)
    print("Ed25519 OK")
