"""Il sorriso di Leonardo: denti da latte e tre espressioni di gioia. Si accende con DENTI=latte, lo chiama espressioni.prepara().

Denti: due strisce continue, destra e sinistra, con in mezzo la fessura fra gli incisivi. Fra un dente e l'altro la superficie
fa una valle larga e il bordo risale tondo: ombre morbide, non tagli. Separati uno a uno sembravano una dentiera.
Bocche: ogni forma e' una coppia di chiavi (sx, dx) in piu'; i denti di sopra ne seguono la curva.
Le misure sono scritte sul volto di oggi e portate su quello ricevuto con _oggi e _qui: valgono anche se PAR cambia.
"""
import hashlib
import inspect
import os
import pickle

import numpy as np

import espressioni as E
from geo import *

LATI = E.LATI
# il volto su cui sono scritte le misure: bocca, occhi, sotto del mento (cm)
RIF = dict(bocca_l=2.35, bocca_z=-6.03, occhio_x=4.10, occhio_z=0.05, mento=-10.0)

# larga = semilarghezza; zc, za = quota della riga al centro e agli angoli; su, giu = quanto si scostano le labbra
# tondo = (a, b): la fessura e' (1 - |u|^a)^0.5, che agli angoli si chiude tonda e non a punta; per il labbro di sopra elevata a b
# guancia = quanto si raccoglie e di quanto sale; denti = (quota, curva) di quelli di sopra; fondo = di quanto la gola si allontana
# sotto = di quanto i denti di sotto scendono e rientrano: nel sorriso si devono vedere quelli di sopra
BOCCHE = {
    "scoperta": dict(larga=3.40, zc=-6.02, za=-4.90, su=0.36, giu=0.72, tondo=(2.4, 1.4), guancia=(0.95, 0.2), denti=(0.12, 0.034), sotto=(1.5, 0.8), fondo=0.8),
    "felice": dict(larga=4.15, zc=-6.08, za=-4.50, su=0.32, giu=0.92, tondo=(3.6, 1.0), guancia=(1.45, 0.5), denti=(-0.10, 0.064), sotto=(2.4, 0.7), fondo=0.8),
    "risata": dict(larga=4.10, zc=-5.92, za=-4.58, su=0.36, giu=1.00, tondo=(3.2, 1.2), guancia=(1.60, 0.7), denti=(0.10, 0.056), sotto=(1.9, 0.7), fondo=1.6),
}


# --- dal volto di oggi a quello ricevuto --------------------------------------------------------------
def _tappe(t):
    zm = float(-lancia(lambda P: t._volto(P, True), np.array([[0.0, -5.0, t.p["bocca_z"]]]), np.array([[0.0, 0, -1]]), 0.0)[0]) + t.p["bocca_z"]
    q = np.array([zm, t.p["bocca_z"], t.E[1][2]])
    return q, np.array([RIF["mento"], RIF["bocca_z"], RIF["occhio_z"]]), t.p["bocca_l"] / RIF["bocca_l"], t.E[1][0] / RIF["occhio_x"]


def _porta(z, da, a):
    """Interpola le quote note e oltre gli estremi prosegue con lo stesso passo."""
    return np.interp(z, da, a) + np.minimum(z - da[0], 0) + np.maximum(z - da[-1], 0)


def _oggi(t, x, z):
    q, rif, kb, ko = t.tappe_sorriso
    z = _porta(z, q, rif)
    return x / (kb + (ko - kb) * gradino(z, -6.0, 0.0)), z


def _qui(t, x, z):
    q, rif, kb, ko = t.tappe_sorriso
    return x * (kb + (ko - kb) * gradino(z, -6.0, 0.0)), _porta(z, rif, q)


# --- bocche ------------------------------------------------------------------------------------------
def bocche(t):
    """{chiave: spostamento}: come espressioni.sorrisi, con gli angoli tondi e il labbro che fa un bordo."""
    t.tappe_sorriso = _tappe(t)
    x, z = t.V[:, 0], t.V[:, 2]
    L = t.p["bocca_l"]
    kb = L / RIF["bocca_l"]
    d, sopra, sciolto = E._lembi(t)
    davanti = gradino(-t.V[:, 1], 0.5, 5.0) * sciolto
    qui = lambda a, b: tuple(float(v) for v in _qui(t, np.float64(a), np.float64(b)))
    ferme = [(0, -2.6), (0, -4.1), (0, 1), (0, 4), (0, 8)] + [(s * a, b) for s in (1, -1) for a, b in (
        (1.5, -2.6), (1.35, -3.9), (1.7, 0), (3, 4), (6, 4.5), (4, 8), (7.8, 1), (4.2, 0), (2.4, -1.4), (4.2, -1.9), (6.2, -1.2), (8.3, -2.5), (8.2, -5.2))]
    ferme = [qui(a, b) for a, b in ferme + [(0, -9.6), (3, -9.6), (-3, -9.6), (6, -8.6), (-6, -8.6)]]
    lontano = np.min([gradino(np.hypot(x - t.E[s][0], z - t.E[s][2]), 3.0, 4.2) for s in (1, -1)], 0)
    out = {}
    for nome, b in BOCCHE.items():
        larga, zc, za = b["larga"] * kb, *(qui(0, b[k])[1] for k in ("zc", "za"))
        arco = lambda a: 0.55 * a ** 2.2 + 0.45 * gradino(a, 0, 1)            # verso l'angolo smette di salire: niente punta all'insu'
        riga = [(L * a, t._bocca_z(L * a), (larga - L) * a, zc + (za - zc) * arco(abs(a)) + 0.05 * a - t._bocca_z(L * a)) for a in np.linspace(-1, 1, 15)]
        # sotto l'occhio la pelle quasi non sale: spinta contro la palpebra ferma ci si accavallerebbe
        cede = 0.25 + 0.75 * np.min([gradino(np.hypot(x - t.E[s][0], z - t.E[s][2]), 2.6, 4.4) for s in (1, -1)], 0)
        k = min((b["larga"] - RIF["bocca_l"]) / 1.9, 1.0)
        e = (b["za"] + 4.92) / 1.1 + 1
        for s in (1, -1):
            for a, q, dx, dz in ((3.0, -4.1, 0.55, 0.42), (4.6, -3.7, 0.30, 0.35), (6.2, -4.3, 0.22, 0.32), (3.2, -5.65, 1.70, 1.12), (4.5, -5.6, 1.05, 0.70),
                                 (5.8, -5.7, 0.55, 0.45), (3.0, -7.1, 0.95, 0.45), (4.8, -7.3, 0.60, 0.28), (6.6, -7.0, 0.25, 0.15)):
                a, q = qui(s * a, q)
                riga.append((a, q, s * dx * k * kb, dz * k * e))
        m = np.flatnonzero(davanti > 1e-4)
        w = E._maniglie(t, riga, ferme)(t.V[m]) * davanti[m, None]
        # allontanandosi dalla riga l'apertura si allarga oltre l'angolo: sulla pelle attorno niente gradino
        u = np.abs(x) / (L * (1 + 0.45 * np.minimum(np.abs(d), 1.5)))
        q = np.sqrt(np.clip(1 - u ** b["tondo"][0], 0, 1))
        apre = kb * np.where(sopra, b["su"] * np.exp(-np.abs(d) / 0.9) * q ** (b["tondo"][1] - 1), -b["giu"] * np.exp(-np.abs(d) / 1.7)) * q
        scorre = np.zeros_like(t.V)
        scorre[m, 0], scorre[m, 2] = w[:, 0] * cede[m], w[:, 1] * cede[m] + apre[m] * davanti[m]
        scorre = E._distendi(t, scorre, 60, davanti > 0)
        forza, sale = b["guancia"]
        # il labbro si arrotola appena in fuori: senza, il bordo della bocca sembra ritagliato
        orlo = 0.09 * kb * campana(np.abs(d) - 0.24, 0.20) * np.sqrt(np.clip(1 - (np.abs(x) / (1.06 * L)) ** 4, 0, 1))

        def rilievo(P):
            a, h = _oggi(t, np.abs(P[:, 0]), P[:, 2])
            g, y = b["larga"], b["za"]
            piega = tubo(np.stack([a, h, 0 * a], 1), [(g - 0.8, y + 1.05, 0), (g + 0.05, y + 0.72, 0), (g + 0.55, y + 0.15, 0), (g + 0.55, y - 0.5, 0)], [0, 0, 0, 0])
            r = -0.13 * k * campana(piega, 0.60) * gradino(a, g - 1.4, g) - 0.16 * k * campana(np.hypot(a - g - 0.35, h - y - 0.05), 0.80)
            r += forza * k * E._mela(a, h - 0.35 * sale)
            r += sale * lontano[mossi] * (0.35 * E._mela(a, h - 0.5) + 0.16 * np.exp(-((a - 4.7) / 1.9) ** 2 - ((h + 2.6) / 0.8) ** 2))
            return (r * cede[mossi] + orlo[mossi]) * davanti[mossi]
        mossi = np.abs(scorre).max(1) > 1e-5
        D = E._scorri(t, scorre, rilievo, 0 * t.V, (1, 1, 1, 0.95, 0.85))
        I, th = t.toppe["bocca", 0]
        for anello, w, basso in ((18, 0, .15), (19, .15, .5), (20, .6, .9), (21, 1.0, .9)):      # la gola si allontana e fa posto alla lingua
            D[I[anello], 1] += w * b["fondo"]
            D[I[anello], 2] -= basso * 0.8 * b["fondo"] * np.clip(-np.sin(th), 0, 1)
        for l, s in LATI:
            out[f"bocca_{nome}_{l}"] = D * gradino(s * x, -1.6, 1.6)[:, None]
    # la palpebra di sotto sale oltre gli angoli e si inarca: l'occhio diventa una mezzaluna
    for l, s in LATI:
        out["palpebra_luna_" + l] = E.palpebra_ride(t, s, 57.0)
    return out


def chiavi_pronte(t):
    """Da cache, come espressioni.chiavi_pronte ma in un file suo: quello delle altre chiavi non si tocca."""
    codice = [inspect.getsource(f) for f in (_tappe, _porta, _oggi, _qui, bocche, E._lembi, E._maniglie, E._cotangenti, E._distendi, E._mela, E.palpebra_ride, E._scorri)]
    firma = hashlib.sha1(repr((codice, BOCCHE, RIF)).encode() + t.V.tobytes()).hexdigest()[:12]
    cartella = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "render", ".cache")
    file = os.path.join(cartella, f"sorriso_{firma}.pkl")
    if os.path.exists(file):
        with open(file, "rb") as h:
            return pickle.load(h)
    K = {k: v.astype(np.float32) for k, v in bocche(t).items()}
    for vecchio in os.listdir(cartella):
        if vecchio.startswith("sorriso_"):
            os.remove(os.path.join(cartella, vecchio))
    with open(file, "wb") as h:
        pickle.dump(K, h)
    return K


# --- denti e lingua ----------------------------------------------------------------------------------
# dal centro verso il fondo: (larghezza, altezza, di quanto il bordo resta piu' su, sporge, tondo). Alti quanto larghi, come i denti da latte.
SOPRA = {1: ((.98, .98, .00, .00, .11), (.80, .86, .09, -.02, .14), (.80, .92, .03, .02, .20), (.95, .80, .10, .00, .12), (1.05, .76, .14, .00, .11)),
         -1: ((.96, .97, .025, .02, .12), (.82, .88, .06, .00, .14), (.79, .90, .05, .00, .19), (.95, .80, .08, .01, .12), (1.05, .76, .14, .00, .11))}
SOTTO = {1: ((.60, .72, .00, .00, .09), (.64, .72, .03, .02, .10), (.70, .74, .00, .00, .15), (.90, .66, .05, .00, .11), (1.0, .66, .05, .00, .11)),
         -1: ((.61, .72, .02, .02, .09), (.63, .70, .00, .00, .10), (.70, .74, .02, .01, .15), (.90, .66, .05, .00, .11), (1.0, .66, .05, .00, .11))}
FESSURA = 0.09


def _striscia(misure, fessura, spessore, passo=0.022):
    """Meta' arcata: per ogni ascissa (distanza dal centro lungo l'arco) altezza, bordo, incavo e quanto e' in ombra."""
    confini = fessura / 2 + np.r_[0, np.cumsum([m[0] for m in misure])]
    c = np.arange(confini[0], confini[-1] + 1e-6, passo)
    i = np.clip(np.searchsorted(confini, c, "right") - 1, 0, len(misure) - 1)
    M = np.array(misure)[i]
    s = np.clip((c - confini[i]) / M[:, 0] * 2 - 1, -1, 1)
    # alle due estremita' della striscia il dente si chiude tondo; fra i denti la valle si ferma prima
    capo = np.sqrt(np.clip(1 - (1 - np.minimum(c - confini[0], confini[-1] - c) / 0.13).clip(0) ** 2, 0.02, 1))
    valle = np.abs(s) ** 5
    bordo = M[:, 2] + M[:, 4] * (1 - np.sqrt(np.clip(1 - np.abs(s) ** 3.0, 0, 1)))
    return dict(c=c, alto=M[:, 1], bordo=bordo, sporge=M[:, 3] - 0.05 * s ** 2 - 0.055 * valle, spesso=spessore * (1 - 0.12 * valle) * capo, capo=capo,
                ombra=np.clip(np.abs(s) ** 9, 0, 1))


def denti_e_lingua(t):
    """[(nome, V, F, ombra per vertice, si muove con la mandibola)] in cm."""
    kb, zb = t.p["bocca_l"] / RIF["bocca_l"], t.p["bocca_z"]
    f = lambda P: t._volto(P, True)
    xs = np.linspace(0, 4.6 * kb, 90)
    ys = -5 - lancia(f, np.stack([xs, xs * 0 - 5, xs * 0 + zb], 1), np.tile([0.0, -1, 0], (90, 1)), 0.0)
    ys = ys + E.INCASSO + 0.004 * xs ** 2
    arco = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]
    th = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    sez = np.stack([np.cos(th), np.sin(th)], 1)
    sez /= (np.abs(sez) ** 3.2).sum(1, keepdims=True) ** (1 / 3.2)

    def posto(c):
        """Punto dell'arcata e direzione verso l'esterno, per ascisse positive o negative."""
        a, s = np.abs(c), np.where(c < 0, -1, 1)
        P = np.stack([s * np.interp(a, arco, xs), np.interp(a, arco, ys)], 1)
        T = np.stack([np.interp(a + .06, arco, xs) - np.interp(a - .06, arco, xs), np.interp(a + .06, arco, ys) - np.interp(np.abs(a - .06), arco, ys)], 1)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        return P, np.stack([s * T[:, 1], -T[:, 0]], 1)

    def quad(n, m, base, gira):
        I = np.arange(n * m).reshape(n, m) + base
        F = np.vstack([np.stack([p, np.roll(p, -1), np.roll(q, -1), q], 1) for p, q in zip(I[:-1], I[1:])])
        return F if gira else F[:, ::-1]

    def arcata(misure, fessura, taglio, verso, dietro):
        V, F, O = [], [], []
        for s in (1, -1):
            S = _striscia(misure[s], fessura, 0.17)
            P, N = posto(s * S["c"] * kb)
            alto = S["alto"] * kb
            fondo = taglio + verso * S["bordo"] * kb           # bordo che taglia
            cima = taglio + verso * alto * 1.12
            meta, mezza = (fondo + cima) / 2, np.abs(cima - fondo) / 2 * S["capo"]
            y = (S["spesso"][:, None] * sez[None, :, 0] + (S["sporge"] - 0.17 - dietro)[:, None]) * kb
            # verso il taglio il dente si assottiglia e rientra appena
            giu = np.clip(-verso * sez[:, 1], 0, 1)[None] ** 2
            y = y - 0.05 * kb * giu
            Q = np.concatenate([P[:, None] + y[..., None] * N[:, None], (meta[:, None] + mezza[:, None] * sez[None, :, 1])[..., None]], 2)
            F.append(quad(len(P), len(sez), sum(map(len, V)), s > 0))
            V.append(Q.reshape(-1, 3))
            # la valle si scurisce appena, e piu' vicino alla gengiva
            gola = 0.5 + 0.5 * verso * sez[:, 1]
            O.append(np.clip(S["ombra"][:, None] * 0.4 + 0.35 * gola[None] ** 3, 0, 1).ravel())
        return np.vstack(V), np.vstack(F), np.concatenate(O)

    def gengiva(quota, dietro, spesso, alto):
        c = np.linspace(-1, 1, 121) * arco[-1] * 0.85
        P, N = posto(c)
        a = 2 * np.pi * np.arange(20) / 20
        y = (spesso * np.cos(a) - 0.17 - dietro) * kb
        Q = np.concatenate([P[:, None] + y[None, :, None] * N[:, None], np.broadcast_to((quota + alto * kb * np.sin(a))[None, :, None], (121, 20, 1))], 2)
        return Q.reshape(-1, 3), quad(121, 20, 0, True), np.zeros(121 * 20)
    taglio, sotto = zb - 0.42 * kb, zb - 0.34 * kb
    B, FB = sfera_quad(20)
    lingua = B * np.array([2.05, 2.0, 0.66]) * kb
    lingua[:, 2] -= 0.16 * kb * campana(B[:, 0], 0.13) * (B[:, 2] > 0) * gradino(B[:, 1], -1.0, -0.3)
    lingua[:, 2] += 0.22 * kb * B[:, 1]                            # la punta sta piu' in basso del dorso
    lingua += [0, ys[0] + 2.55 * kb, zb - 0.95 * kb]
    return [("denti_sopra", *arcata(SOPRA, FESSURA, taglio, 1, 0.0), False), ("gengiva_sopra", *gengiva(taglio + 1.17 * kb, 0.03, 0.185, 0.36), False),
            ("denti_sotto", *arcata(SOTTO, 0.03, sotto, -1, 0.24), True), ("gengiva_sotto", *gengiva(sotto - 0.88 * kb, 0.55, 0.15, 0.26), True),
            ("lingua", lingua, FB, np.zeros(len(B)), True)]


def curva(t, V, quota, giro):
    """Denti spostati in quota e incurvati come il labbro: l'arcata sale verso i lati, un filo di piu' a sinistra."""
    kb = t.p["bocca_l"] / RIF["bocca_l"]
    x = V[:, 0] / kb
    return V + np.stack([0 * x, 0 * x, kb * (quota + 0.035 * x + giro * x ** 2 + 0.03 * giro * x ** 4)], 1)


def mandibola(V):
    """Rotazione della chiave `apertura` di espressioni.campi."""
    a = E.APRE / 10.0
    q = V - E.CARDINE
    return np.stack([V[:, 0], E.CARDINE[1] + q[:, 1] * np.cos(a) - q[:, 2] * np.sin(a), E.CARDINE[2] + q[:, 1] * np.sin(a) + q[:, 2] * np.cos(a)], 1)


def pezzi(t):
    """[(nome, V, F, ombra, {chiave della testa: V spostati})]. Le bocche valgono meta' per lato."""
    kb = t.p["bocca_l"] / RIF["bocca_l"]
    out = []
    for nome, V, F, ombra, mobile in denti_e_lingua(t):
        V = curva(t, V, 0, 0.02 if nome != "lingua" else 0)
        K = {}
        if mobile:
            K["apertura"] = mandibola(V)
            if nome == "lingua":
                K["apertura"] = K["apertura"] + [0, 0, 0.25 * kb]          # non si abbandona del tutto con la mandibola
            for b, v in {**BOCCHE, "gioia": dict(sotto=(0.9, 1.1), denti=(0, .05))}.items():
                scende = v["sotto"][0] if nome != "lingua" else min(v["sotto"][0], 1.9)      # piu' giu' la lingua buca il mento
                G = curva(t, V, -0.42 * scende, v["denti"][1] if nome != "lingua" else 0)
                if nome != "lingua":             # nel sorriso si vedono i denti di sopra: quelli di sotto si tirano indietro
                    G = G + [0, v["sotto"][1] * kb, 0]
                for l, _ in LATI:
                    K[f"bocca_{b}_{l}"] = (V + G) / 2
        else:
            for c, dietro, su in (("labbra_avanti", 0.25, 0.6), ("bocca_o", 0.25, 0.7)):
                K[c] = V + [0, dietro, su]
            for b, v in {**BOCCHE, "gioia": dict(denti=(-0.28, 0.055))}.items():
                for l, _ in LATI:
                    K[f"bocca_{b}_{l}"] = (V + curva(t, V, *v["denti"])) / 2
        out.append((nome, V, F, ombra, K))
    return out


if __name__ == "__main__":
    # .venv/Scripts/python.exe src/sorriso.py : prepara la cache senza occupare la GPU
    import leonardo
    dati, _ = leonardo.testa_pronta()
    print(f"sorriso: {len(chiavi_pronte(dati))} chiavi, volto {np.round(_tappe(dati)[0], 2)}")
