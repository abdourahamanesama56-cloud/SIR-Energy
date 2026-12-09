"""Moteur du prototype SIR Energy Intelligence.

Toutes les données sont SYNTHÉTIQUES : elles ne viennent pas des installations de la SIR.
Les hypothèses financières reprennent le livrable « Projet pilote – Équipe 2 » (version corrigée).
"""
from __future__ import annotations

import json
import logging
import pathlib
import sqlite3
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestRegressor

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
DB = DATA / "sir_energy.db"
SEED = 42

# --- Période simulée : 60 jours horaires, la dernière journée contient les anomalies injectées
START = pd.Timestamp("2026-10-08 00:00")
DAYS = 60
END = START + pd.Timedelta(days=DAYS) - pd.Timedelta(hours=1)
ANOM_START = END - pd.Timedelta(hours=23)  # début des dernières 24 h
# jours 0-42 : entraînement RF ; 43-48 : entraînement IF ; 49-52 : calcul du seuil IF ; 53-59 : évaluation
TRAIN_DAYS, THRESH_DAY, CALIB_DAYS = 43, 49, 53

# --- Hypothèses du livrable corrigé (M FCFA)
ASSIETTE_MFCFA = 1500.0   # assiette simulée du pilote (25 % de la facture énergétique)
CAPEX_MFCFA = 70.0
OPEX_MFCFA = 8.0          # par an
SCENARIOS = {"Prudent": 0.03, "Médian": 0.05, "Haut": 0.08}
TAUX_ACTU = 0.10          # hypothèse du prototype (non fournie par le livrable)
HORIZON_ANS = 5           # hypothèse du prototype (non fournie par le livrable)

# 17 équipements du sous-périmètre « Utilités » (Livrable : 2+2+4+3+4+2)
EQUIP = pd.DataFrame(
    [
        ("CH-01", "Chaudière vapeur HP/MP n°1", "Chaudière", 480, 0.15, 0.0015),
        ("CH-02", "Chaudière vapeur HP/MP n°2", "Chaudière", 360, 0.15, 0.0015),
        ("PT-01", "Poste HT/BT n°1 (pertes et auxiliaires)", "Transformateur", 55, 0.40, 0.002),
        ("PT-02", "Poste HT/BT n°2 (pertes et auxiliaires)", "Transformateur", 45, 0.40, 0.002),
        ("TGBT-01", "TGBT n°1 (charges diverses)", "TGBT", 140, 0.35, 0.004),
        ("TGBT-02", "TGBT n°2 (charges diverses)", "TGBT", 120, 0.35, 0.004),
        ("TGBT-03", "TGBT n°3 (charges diverses)", "TGBT", 100, 0.35, 0.004),
        ("TGBT-04", "TGBT n°4 (charges diverses)", "TGBT", 80, 0.35, 0.004),
        ("C-01", "Compresseur d'air n°1", "Compresseur", 190, 0.45, 0.010),
        ("C-02", "Compresseur d'air n°2", "Compresseur", 170, 0.45, 0.010),
        ("C-03", "Compresseur d'air n°3 (secours)", "Compresseur", 90, 0.50, 0.010),
        ("MP-01", "Motopompe de refroidissement n°1", "Motopompe", 110, 0.20, 0.008),
        ("MP-02", "Motopompe de refroidissement n°2", "Motopompe", 105, 0.20, 0.008),
        ("MP-03", "Motopompe de refroidissement n°3", "Motopompe", 95, 0.20, 0.008),
        ("MP-04", "Motopompe de refroidissement n°4", "Motopompe", 60, 0.20, 0.008),
        ("TAR-01", "Tour aéroréfrigérante n°1", "Tour aéroréfrigérante", 55, 0.25, 0.012),
        ("TAR-02", "Tour aéroréfrigérante n°2", "Tour aéroréfrigérante", 50, 0.25, 0.012),
    ],
    columns=["id", "nom", "type", "base", "talon", "beta"],
)
EQ_TYPE = dict(zip(EQUIP.id, EQUIP.type))

ALERT_LABEL = {
    "Compresseur": "Surconsommation électrique",
    "Chaudière": "Dérive du rendement thermique",
    "Motopompe": "Consommation spécifique élevée",
    "Tour aéroréfrigérante": "Surconsommation des ventilateurs",
    "Transformateur": "Écart à la ligne de base",
    "TGBT": "Écart à la ligne de base",
}
RECO = {
    "Compresseur": [
        "Rechercher les fuites d'air comprimé (écoute ultrasons) et mesurer le talon hors production.",
        "Vérifier la régulation charge/vide et la pression de consigne (chaque bar en trop coûte environ 7 % d'énergie).",
        "Contrôler les filtres d'aspiration et le refroidissement avant de relancer le compresseur.",
    ],
    "Chaudière": [
        "Contrôler l'excès d'air et le taux d'O₂ des fumées, puis régler le brûleur.",
        "Inspecter l'encrassement des surfaces d'échange et la qualité de l'eau d'alimentation (purges).",
        "Comparer le rendement à la ligne de base avant d'envisager un arrêt d'entretien.",
    ],
    "Motopompe": [
        "Vérifier le point de fonctionnement sur la courbe de la pompe et le colmatage des filtres.",
        "Contrôler l'usure de la roue et l'alignement de l'accouplement.",
        "Étudier le séquencement des groupes pour éviter de faire tourner une pompe en surplus.",
    ],
    "Tour aéroréfrigérante": [
        "Contrôler les ventilateurs (pas des pales, courroies) et l'encrassement du ruissellement.",
        "Adapter le nombre de ventilateurs en marche à la température de l'eau.",
    ],
    "Transformateur": [
        "Contrôler le facteur de puissance et le déséquilibre des phases ; faire une thermographie.",
    ],
    "TGBT": [
        "Identifier le départ qui dérive (sous-comptage) et vérifier les charges non essentielles.",
    ],
}
TRUTH = [  # anomalies injectées (vérité terrain, utilisée uniquement pour évaluer le prototype)
    ("C-02", 8, 20), ("MP-03", 14, 23), ("CH-01", 10, 23),
]


def fr(x: float, d: int = 1) -> str:
    """Format français : espace fine pour les milliers, virgule décimale."""
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


# ---------------------------------------------------------------------------------------------
# 1. Données synthétiques
# ---------------------------------------------------------------------------------------------
def generate() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    idx = pd.date_range(START, periods=DAYS * 24, freq="h")
    n = len(idx)
    h, dow = idx.hour.to_numpy(), idx.dayofweek.to_numpy()
    temp = 27 + 4 * np.sin((h - 9) * np.pi / 12) + np.repeat(rng.normal(0, 1.2, DAYS), 24) + rng.normal(0, 0.4, n)
    charge = np.clip(1 + 0.5 * pd.Series(rng.normal(0, 1, n)).ewm(span=48).mean().to_numpy(), 0.85, 1.12)
    debit = 480 * charge  # charge traitée simulée (t/h)
    last = (idx >= ANOM_START)

    frames = []
    for e in EQUIP.itertuples():
        kwh = e.base * (e.talon + (1 - e.talon) * charge) * (1 + e.beta * (temp - 28))
        kwh = kwh * np.where((e.type == "TGBT") & (h >= 7) & (h <= 17) & (dow < 5), 1.10, 1.0)
        kwh = kwh * rng.normal(1, 0.015, n)
        rend = np.full(n, np.nan)
        if e.type == "Chaudière":
            rend = 88 + rng.normal(0, 0.25, n)
            if e.id == "CH-01":  # dérive du rendement : -4 points au fil de la journée
                rend = rend - np.where(last, 4 * np.clip((h - 6) / 10, 0, 1), 0.0)
            kwh = kwh * 88 / rend
        if e.id == "C-02":  # surconsommation +18 %
            kwh = kwh * np.where(last & (h >= 8) & (h <= 20), 1 + 0.18 * np.clip((h - 7) / 2, 0, 1), 1.0)
        if e.id == "MP-03":  # consommation spécifique élevée +12 %
            kwh = kwh * np.where(last & (h >= 14), 1.12, 1.0)
        valide = rng.random(n) >= 0.007  # ~0,7 % de points manquants
        kwh = pd.Series(kwh).where(valide).interpolate(limit=4, limit_direction="both").to_numpy()
        frames.append(pd.DataFrame({"ts": idx, "equip": e.id, "kwh": kwh, "valide": valide,
                                    "temp": temp, "debit": debit, "rendement": rend}))
    df = pd.concat(frames, ignore_index=True).sort_values(["equip", "ts"]).reset_index(drop=True)
    df["jour"] = (df.ts - START).dt.days
    return df


# ---------------------------------------------------------------------------------------------
# 2. Modèles : Random Forest (attendu) -> Isolation Forest (anomalies) -> Prophet (prévisions)
# ---------------------------------------------------------------------------------------------
def _features(df: pd.DataFrame) -> pd.DataFrame:
    X = pd.DataFrame({"heure": df.ts.dt.hour, "jour_sem": df.ts.dt.dayofweek, "temp": df.temp, "debit": df.debit})
    for eid in EQUIP.id:
        X[f"eq_{eid}"] = (df.equip == eid).astype(int)
    return X


def detect(mes: pd.DataFrame, calib: np.ndarray, q: float = 0.005, min_ecart: float = 0.03):
    """Applique le seuil d'Isolation Forest (quantile q des scores de calibration) + écart minimal."""
    thr = float(np.quantile(calib, q))
    m = mes[mes.jour >= CALIB_DAYS].copy()
    m["flag"] = (m.score < thr) & (m.m6.abs() >= min_ecart)
    return m, thr


def episodes(m: pd.DataFrame, tarif: float, rend_base: dict[str, float]) -> pd.DataFrame:
    """Regroupe les heures signalées en alertes (≥ 2 h, trous de 2 h tolérés)."""
    rows = []
    for eq, g in m[m.flag].groupby("equip"):
        g = g.sort_values("ts")
        grp = (g.ts.diff() > pd.Timedelta(hours=3)).cumsum()
        for _, e in g.groupby(grp):
            if len(e) < 2:
                continue
            d, f = e.ts.min(), e.ts.max()
            sub = m[(m.equip == eq) & (m.ts >= d) & (m.ts <= f)]
            exces = float((sub.kwh - sub.attendu).sum())
            pts = np.nan
            if EQ_TYPE[eq] == "Chaudière":
                pts = float(sub.rendement.tail(3).mean() - rend_base[eq])
            rows.append({"equip": eq, "type": EQ_TYPE[eq], "description": ALERT_LABEL[EQ_TYPE[eq]],
                         "debut": d, "fin": f, "heures": len(sub),
                         "ecart_pct": 100 * exces / float(sub.attendu.sum()), "rendement_pts": pts,
                         "kwh_exces": exces, "cout_fcfa": exces * tarif,
                         "actif": bool(f >= ANOM_START)})
    out = pd.DataFrame(rows, columns=["equip", "type", "description", "debut", "fin", "heures", "ecart_pct",
                                      "rendement_pts", "kwh_exces", "cout_fcfa", "actif"])
    return out.sort_values("debut").reset_index(drop=True)


def _forecast(y: pd.Series, horizon: int) -> tuple[pd.DataFrame, str]:
    """Prophet si disponible, sinon profil saisonnier heure × jour de semaine."""
    future = pd.date_range(y.index[-1] + pd.Timedelta(hours=1), periods=horizon, freq="h")
    try:
        from prophet import Prophet
        for name in ("cmdstanpy", "prophet"):
            logging.getLogger(name).setLevel(logging.ERROR)
        m = Prophet(daily_seasonality=True, weekly_seasonality=True, yearly_seasonality=False, interval_width=0.8)
        m.fit(pd.DataFrame({"ds": y.index, "y": y.values}))
        p = m.predict(pd.DataFrame({"ds": future}))
        return p[["ds", "yhat", "yhat_lower", "yhat_upper"]], "Prophet"
    except Exception:  # repli volontaire : le prototype reste utilisable sans Prophet
        prof = y.groupby([y.index.dayofweek, y.index.hour]).mean()
        sd = float(y.groupby([y.index.dayofweek, y.index.hour]).std().mean())
        yh = np.array([prof[(t.dayofweek, t.hour)] for t in future])
        return pd.DataFrame({"ds": future, "yhat": yh, "yhat_lower": yh - 1.28 * sd,
                             "yhat_upper": yh + 1.28 * sd}), "Profil saisonnier (repli)"


def build(db_path: pathlib.Path = DB, log=print) -> dict:
    """Génère les données, entraîne les modèles et écrit tout dans SQLite."""
    DATA.mkdir(exist_ok=True)
    log("1/5 Génération des données synthétiques (17 équipements × 60 jours)…")
    df = generate()

    log("2/5 Random Forest : consommation attendue…")
    X = _features(df)
    tr = (df.jour < TRAIN_DAYS) & df.valide
    rf = RandomForestRegressor(n_estimators=150, min_samples_leaf=3, random_state=SEED, n_jobs=-1)
    rf.fit(X[tr], df.kwh[tr])
    df["attendu"] = rf.predict(X)
    df["ecart"] = (df.kwh - df.attendu) / df.attendu
    g = df.groupby("equip")["ecart"]
    df["m6"] = g.transform(lambda s: s.rolling(6, min_periods=3).mean())
    df["m12"] = g.transform(lambda s: s.rolling(12, min_periods=6).mean())

    log("3/5 Isolation Forest : détection des anomalies…")
    feats = ["ecart", "m6", "m12"]
    ok = df[feats].notna().all(axis=1)
    cal_fit = ok & (df.jour >= TRAIN_DAYS) & (df.jour < THRESH_DAY) & df.valide
    cal = ok & (df.jour >= THRESH_DAY) & (df.jour < CALIB_DAYS) & df.valide  # jours mis de côté : seuil non biaisé
    iforest = IsolationForest(n_estimators=200, random_state=SEED, contamination="auto")
    iforest.fit(df.loc[cal_fit, feats])
    df["score"] = np.nan
    df.loc[ok, "score"] = iforest.score_samples(df.loc[ok, feats])
    calib = df.loc[cal, "score"].to_numpy()

    base = df[df.jour < CALIB_DAYS].groupby("ts").kwh.sum().mean()
    tarif = ASSIETTE_MFCFA * 1e6 / (base * 8760)  # FCFA par kWh éq., calibré sur l'assiette du livrable
    rend_base = df[(df.jour < CALIB_DAYS) & df.rendement.notna()].groupby("equip").rendement.mean().to_dict()

    m, thr = detect(df, calib)
    alertes = episodes(m, tarif, rend_base)
    alertes.insert(0, "id", [f"A{i + 1:02d}" for i in range(len(alertes))])
    alertes["statut"] = "À valider"
    # évaluation sur la vérité terrain injectée
    found = 0
    for eq, h0, h1 in TRUTH:
        w0, w1 = ANOM_START + pd.Timedelta(hours=h0), ANOM_START + pd.Timedelta(hours=h1)
        found += int(((alertes.equip == eq) & (alertes.debut <= w1) & (alertes.fin >= w0)).any())
    good = 0
    for a in alertes.itertuples():
        good += int(any(a.equip == eq and a.debut <= ANOM_START + pd.Timedelta(hours=h1)
                        and a.fin >= ANOM_START + pd.Timedelta(hours=h0) for eq, h0, h1 in TRUTH))
    precision = good / len(alertes) if len(alertes) else float("nan")

    log("4/5 Prophet : prévisions de la consommation totale…")
    tot = df.groupby("ts").kwh.sum()
    cut = START + pd.Timedelta(days=56)
    bt, _ = _forecast(tot[tot.index < cut], 72)
    real = tot.reindex(bt.ds).to_numpy()
    mape = float(np.mean(np.abs(real - bt.yhat.to_numpy()) / real))
    bt["type"] = "backtest"
    pr, methode = _forecast(tot[tot.index < ANOM_START], 72)
    pr["type"] = "prevision"
    prev = pd.concat([bt, pr], ignore_index=True)

    log("5/5 Écriture de la base SQLite…")
    keep = ["ts", "equip", "kwh", "attendu", "ecart", "m6", "m12", "score", "valide", "temp", "debit", "rendement", "jour"]
    meta = {"tarif": tarif, "mape": mape, "methode": methode, "precision": precision,
            "rappel": found / len(TRUTH), "seuil_defaut": thr, "genere": datetime.now().isoformat(timespec="seconds"),
            "rend_base": rend_base, "base_kwh_h": float(base)}
    with sqlite3.connect(db_path) as con:
        df[keep].to_sql("mesures", con, if_exists="replace", index=False)
        EQUIP.to_sql("equipements", con, if_exists="replace", index=False)
        alertes.to_sql("alertes", con, if_exists="replace", index=False)
        prev.to_sql("previsions", con, if_exists="replace", index=False)
        pd.DataFrame({"score": calib}).to_sql("calib", con, if_exists="replace", index=False)
        con.execute("DROP TABLE IF EXISTS meta")
        con.execute("CREATE TABLE meta (cle TEXT PRIMARY KEY, valeur TEXT)")
        con.executemany("INSERT INTO meta VALUES (?, ?)", [(k, json.dumps(v)) for k, v in meta.items()])
    joblib.dump({"random_forest": rf, "isolation_forest": iforest, "features": list(X.columns)}, DATA / "modeles.joblib")
    log(f"Terminé : {len(alertes)} alerte(s), MAPE prévision {100 * mape:.1f} %, tarif {tarif:.1f} FCFA/kWh éq.")
    return meta


def load(db_path: pathlib.Path = DB) -> dict:
    with sqlite3.connect(db_path) as con:
        mes = pd.read_sql("SELECT * FROM mesures", con, parse_dates=["ts"])
        alertes = pd.read_sql("SELECT * FROM alertes", con, parse_dates=["debut", "fin"])
        prev = pd.read_sql("SELECT * FROM previsions", con, parse_dates=["ds"])
        calib = pd.read_sql("SELECT score FROM calib", con).score.to_numpy()
        meta = {k: json.loads(v) for k, v in con.execute("SELECT cle, valeur FROM meta")}
    mes["valide"] = mes.valide.astype(bool)
    alertes["actif"] = alertes.actif.astype(bool)
    return {"mes": mes, "alertes": alertes, "prev": prev, "calib": calib, "meta": meta, "equip": EQUIP}


def set_statut(alert_id: str, statut: str, db_path: pathlib.Path = DB) -> None:
    """Validation humaine : un technicien confirme ou rejette l'alerte (aucune action automatique)."""
    with sqlite3.connect(db_path) as con:
        con.execute("UPDATE alertes SET statut = ? WHERE id = ?", (statut, alert_id))


# ---------------------------------------------------------------------------------------------
# 3. Rentabilité (mêmes formules que le livrable)
# ---------------------------------------------------------------------------------------------
def economie(gain: float, assiette: float = ASSIETTE_MFCFA, capex: float = CAPEX_MFCFA, opex: float = OPEX_MFCFA,
             taux: float = TAUX_ACTU, horizon: int = HORIZON_ANS) -> dict:
    brut = assiette * gain
    net = brut - opex
    payback = capex / net * 12 if net > 0 else float("inf")  # mois
    van = -capex + sum(net / (1 + taux) ** t for t in range(1, horizon + 1))
    roi = (net * horizon - capex) / capex
    return {"brut": brut, "net": net, "payback_mois": payback, "van": van, "roi": roi}
