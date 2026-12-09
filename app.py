"""SIR Energy Intelligence : prototype universitaire (données fictives)."""
from __future__ import annotations

import io

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import core
from core import ANOM_START, END, fr

st.set_page_config(page_title="SIR Energy Intelligence", page_icon="⚡", layout="wide")

BLUE, LIGHT, ORANGE, GREEN, RED, GREY = "#3b82f6", "#dbe7ff", "#f59e0b", "#16a34a", "#dc2626", "#9aa4b2"
TEAL = BLUE
NOTE = "Maquette illustrative : données fictives, non issues des installations de la SIR."
PAGES_URL = {"reco": 4, "rapports": 6}  # liens de la bannière : ?p=reco

SVG = {
    "factory": '<path d="M2 20a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8l-7 5V8l-7 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"/><path d="M17 18h1"/><path d="M12 18h1"/><path d="M7 18h1"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "db": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
    "cash": '<rect width="20" height="12" x="2" y="6" rx="2"/><circle cx="12" cy="12" r="2"/><path d="M6 12h.01M18 12h.01"/>',
    "zap": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
}


def icon(name: str, color: str = "#111827", size: int = 18) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{SVG[name]}</svg>')


st.markdown(
    """
<style>
html,body,[class*="st-"]{font-family:Inter,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",sans-serif}
.block-container{padding-top:1.5rem;max-width:1180px}
header[data-testid="stHeader"]{background:transparent}
section[data-testid="stSidebar"]{background:#f7f8fa;border-right:1px solid #eceef2}
section[data-testid="stSidebar"] [role="radiogroup"]{gap:2px}
section[data-testid="stSidebar"] [role="radiogroup"] label{padding:9px 12px;border-radius:10px;width:100%;cursor:pointer}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]>div>div:first-child{display:none}
[data-testid="stIconMaterial"],span[role="img"][translate="no"]{font-family:"Material Symbols Rounded"!important}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#eef1f6}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#e6efff;color:#2563eb;font-weight:600}
.brand{display:flex;align-items:center;gap:8px;font-weight:700;font-size:1.05rem;margin-bottom:14px}
.prof{display:flex;align-items:center;gap:10px;padding:8px 4px 14px;border-bottom:1px solid #eceef2;margin-bottom:10px}
.prof .av{width:38px;height:38px;border-radius:50%;background:#3b82f6;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:.85rem}
.prof b{display:block;font-size:.92rem}.prof small{color:#8b93a1}
.top{display:flex;justify-content:space-between;align-items:center;margin:0 0 14px}
.ttl{font-size:1.9rem;font-weight:800;color:#111827;letter-spacing:-.02em}
.btn{border:1px solid #e5e7eb;border-radius:10px;padding:8px 16px;font-weight:600;color:#111827!important;text-decoration:none!important;font-size:.88rem;background:#fff}
.ban{display:flex;border-radius:14px;overflow:hidden;background:#3b82f6;color:#fff;margin-bottom:16px;min-height:70px}
.ban .l{display:flex;align-items:center;gap:14px;padding:12px 20px;flex:1}
.ban .ic{width:38px;height:38px;border-radius:50%;background:#000;display:flex;align-items:center;justify-content:center;flex:none}
.ban b{font-size:.98rem}.ban small{display:block;opacity:.88;font-size:.8rem;margin-top:2px}
.ban .r{width:300px;background:repeating-radial-gradient(circle at 78% 50%,#000 0 9px,#1b1b1b 9px 11px);display:flex;align-items:center;justify-content:flex-end;padding:0 20px;clip-path:polygon(14% 0,100% 0,100% 100%,0 100%)}
.ban .r a{background:#fff;color:#111!important;border-radius:8px;padding:8px 16px;font-weight:600;text-decoration:none!important;font-size:.85rem}
.sc{background:#f6f7f9;border-radius:14px;padding:12px 12px 6px}
.sc .sh{display:flex;align-items:center;gap:10px;padding:0 4px 10px;font-weight:600;font-size:.98rem}
.sc .ic{width:34px;height:34px;border-radius:9px;background:#e9ebef;display:flex;align-items:center;justify-content:center}
.sc .sb{display:flex;border-top:1px solid #e6e8ec;padding:10px 0 4px}
.sc .sb>div{flex:1;text-align:center}.sc .sb>div+div{border-left:1px solid #e6e8ec}
.sc b{display:block;font-size:1.12rem;color:#111827}.sc span{color:#8b93a1;font-size:.78rem}
.lab{color:#6b7280;font-size:.95rem;font-weight:500}.big{font-size:1.75rem;font-weight:800;color:#111827;line-height:1.3}
.pill{font-size:.78rem;font-weight:600;border-radius:999px;padding:2px 9px;margin-left:6px;vertical-align:middle}
.pill.up{background:#dcfce7;color:#16a34a}.pill.dn{background:#fee2e2;color:#dc2626}
.sub{color:#9aa4b2;font-size:.78rem}
.s4{display:grid;grid-template-columns:1fr 1fr;gap:0}
.s4>div{padding:12px 10px 14px}.s4>div:nth-child(odd){border-right:1px solid #eceef2}.s4>div:nth-child(-n+2){border-bottom:1px solid #eceef2}
.s4 label{color:#6b7280;font-size:.82rem;display:block}.s4 b{font-size:1.3rem;display:block;margin:2px 0}
.s4 small{font-size:.76rem;color:#6b7280}.up{color:#16a34a}.dn{color:#dc2626}
.alert{display:flex;justify-content:space-between;align-items:center;background:#fff;border:1px solid #eceef2;
 border-radius:12px;padding:10px 16px;margin-bottom:8px}
.alert b{font-size:1rem}.alert span.d{color:#6b7280;font-size:.82rem;display:block}
.alert .x{color:#dc2626;font-weight:700;font-size:1.15rem}
.badge{background:#e6efff;color:#2563eb;border-radius:6px;padding:2px 10px;font-size:.75rem;font-weight:600;margin-left:10px;vertical-align:middle}
div[data-testid="stVerticalBlockBorderWrapper"]{border-color:#eceef2!important;border-radius:14px!important}
</style>
""",
    unsafe_allow_html=True,
)


def kpi(label: str, value: str, color: str = BLUE, sub: str = "") -> str:
    return (f'<div class="sc"><div style="color:#6b7280;font-size:.82rem">{label}</div>'
            f'<div style="font-size:2rem;font-weight:800;line-height:1.2;color:{color}">{value}</div>'
            f'<div class="sub" style="padding-bottom:6px">{sub}</div></div>')


def sc(ic: str, title: str, a: str, la: str, b: str, lb: str) -> str:
    return (f'<div class="sc"><div class="sh"><div class="ic">{icon(ic)}</div>{title}</div>'
            f'<div class="sb"><div><b>{a}</b><span>{la}</span></div><div><b>{b}</b><span>{lb}</span></div></div></div>')


def header(title: str, extra: str = "") -> None:
    st.markdown(f'<div class="top"><div class="ttl">{title}<span class="badge">Démo</span></div><div>{extra}</div></div>',
                unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def _ensure_db() -> bool:
    if not core.DB.exists():
        with st.spinner("Première exécution : génération des données et entraînement des modèles (≈ 30 s)…"):
            core.build(log=lambda *_: None)
    return True


@st.cache_data(show_spinner=False)
def _load(mtime: float) -> dict:
    return core.load()


def data() -> dict:
    _ensure_db()
    return _load(core.DB.stat().st_mtime)


def layout(fig: go.Figure, h: int = 360, compact: bool = False) -> go.Figure:
    fig.update_layout(template="plotly_white", height=h, margin=dict(l=10, r=10, t=40 if compact else 85, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#374151"),
                      title=dict(x=0, y=0.97, yanchor="top"),
                      legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0))
    fig.update_xaxes(gridcolor="#eef0f4", griddash="dash", tickformat="%H:%M<br>%d/%m", hoverformat="%d/%m %H:%M")
    fig.update_yaxes(gridcolor="#eef0f4", griddash="dash")
    return fig


def alert_value(a) -> str:
    if a.type == "Chaudière" and pd.notna(a.rendement_pts):
        return f"{a.rendement_pts:+.0f} pts".replace("-", "−")
    return f"{a.ecart_pct:+.0f} %"


def sg(x: float, d: int = 1, unit: str = " %") -> str:
    return ("+" if x >= 0 else "−") + fr(abs(x), d) + unit


def equip_label(eq: str) -> str:
    return f"{core.EQ_TYPE[eq]} {eq}"


# ---------------------------------------------------------------------------------------------
def page_dashboard(D):
    mes, alertes, meta = D["mes"], D["alertes"], D["meta"]
    m, _ = core.detect(mes, D["calib"])
    last, base = mes[mes.ts >= ANOM_START], mes[mes.jour < core.CALIB_DAYS]
    actives = alertes[alertes.actif]
    eco = core.economie(core.SCENARIOS["Prudent"])
    ok_eq = last[last.valide].equip.nunique()
    dispo = 100 * mes.valide.mean()
    a_val = int((alertes.statut == "À valider").sum())
    sec = lambda d: d.kwh.sum() / d.groupby("ts").debit.first().sum()
    sec_l, sec_b = sec(last), sec(base)
    enpi = 100 * (last.kwh.sum() - last.attendu.sum()) / last.attendu.sum()
    cout = last.kwh.sum() * meta["tarif"]

    header("Tableau de bord", '<a class="btn" href="?p=rapports" target="_self">Voir le rapport</a>')
    st.markdown(
        f'<div class="ban"><div class="l"><div class="ic">{icon("zap", "#fff")}</div><div>'
        f'<b>Le moyen le plus simple de réduire la facture énergétique : traiter les {len(actives)} alertes du jour.</b>'
        f'<small>Le scénario prudent du livrable vise 3 % d\'économie, soit {fr(eco["net"])} M FCFA nets par an.</small></div></div>'
        f'<div class="r"><a href="?p=reco" target="_self">Voir les alertes</a></div></div>', unsafe_allow_html=True)

    c = st.columns(4)
    c[0].markdown(sc("factory", "Équipements", f"{ok_eq}", "Surveillés", f"{len(core.EQUIP) - ok_eq}", "Hors ligne"), unsafe_allow_html=True)
    c[1].markdown(sc("alert", "Alertes", f"{a_val}", "À valider", f"{len(alertes) - a_val}", "Traitées"), unsafe_allow_html=True)
    c[2].markdown(sc("db", "Données", f"{fr(dispo)} %", "Disponibilité", "26", "Capteurs pilote"), unsafe_allow_html=True)
    c[3].markdown(sc("cash", "Économie", f"{fr(eco['net'])} M", "Gain net / an", f"{fr(eco['payback_mois'])}", "Retour (mois)"), unsafe_allow_html=True)
    st.write("")

    with st.container(border=True):
        left, right = st.columns([3, 1.7])
        with left:
            h, sel = st.columns([2, 1.4])
            choix = sel.selectbox("Périmètre", ["Tous les équipements"] + list(core.EQUIP.id), label_visibility="collapsed",
                                  format_func=lambda x: x if x.startswith("Tous") else f"{x} · {core.EQUIP.set_index('id').nom[x]}")
            sub = last if choix.startswith("Tous") else last[last.equip == choix]
            g = sub.groupby("ts")[["kwh", "attendu"]].sum().reset_index()
            ec = 100 * (g.kwh.sum() - g.attendu.sum()) / g.attendu.sum()
            h.markdown(f'<div class="lab">Consommation</div><div class="big">{fr(g.kwh.sum(), 0)}'
                       f'<span class="pill {"dn" if ec > 0 else "up"}">{"↗" if ec > 0 else "↘"} {sg(ec, 2)}</span></div>'
                       f'<div class="sub">({fr(g.kwh.sum() / 24, 0)} kWh éq./h en moyenne, dernières 24 h)</div>', unsafe_allow_html=True)
            fl = m[m.flag & (m.ts >= ANOM_START)]
            if not choix.startswith("Tous"):
                fl = fl[fl.equip == choix]
            peak = fl.assign(d=(fl.kwh - fl.attendu).abs()).sort_values("d").groupby("equip").tail(1)  # 1 point par alerte
            pts = g[g.ts.isin(peak.ts.unique())]
            fig = go.Figure()
            fig.add_scatter(x=g.ts, y=g.attendu, name="Attendue", fill="tozeroy", fillcolor=LIGHT, line=dict(color="#a9c0ee", width=1.5, dash="dash"))
            fig.add_scatter(x=g.ts, y=g.kwh, name="Réelle", fill="tozeroy", fillcolor="rgba(59,130,246,.45)", line=dict(color=BLUE, width=2.5))
            fig.add_scatter(x=pts.ts, y=pts.kwh, name="Anomalie", mode="markers",
                            marker=dict(color=ORANGE, size=11, line=dict(color="#fff", width=2)))
            lo, hi = min(g.kwh.min(), g.attendu.min()), max(g.kwh.max(), g.attendu.max())
            fig.update_yaxes(range=[lo - 0.06 * (hi - lo) - 1, hi + 0.08 * (hi - lo)])
            st.plotly_chart(layout(fig, 300, compact=True), width="stretch")
        with right:
            st.write("")
            st.markdown(
                f'<div class="s4"><div><label>Consommation spécifique</label><b>{fr(sec_l, 2)}</b>'
                f'<small>kWh éq./t · vs base <span class="{"dn" if sec_l > sec_b else "up"}">({sg(100 * (sec_l / sec_b - 1))})</span></small></div>'
                f'<div><label>Écart à l\'attendu (EnPI)</label><b>{sg(enpi)}</b><small>cible : dérive &lt; 2 %</small></div>'
                f'<div><label>Disponibilité des données</label><b>{fr(dispo)} %</b><small>cible ≥ 98,5 % <span class="{"up" if dispo >= 98.5 else "dn"}">●</span></small></div>'
                f'<div><label>Coût estimé (24 h)</label><b>{fr(cout / 1e6, 2)} M</b>'
                f'<small>FCFA · surcoût alertes {fr(actives.cout_fcfa.sum(), 0)}</small></div></div>', unsafe_allow_html=True)

    with st.container(border=True):
        t1, t2, t3 = st.columns([3, 2.2, 1.2])
        t1.markdown('<div style="font-weight:700;font-size:1.05rem;padding-top:6px">Tous les équipements</div>', unsafe_allow_html=True)
        q = t2.text_input("Recherche", placeholder="Rechercher (nom, identifiant)", label_visibility="collapsed")
        with t3.popover("Critères", width="stretch"):
            types = st.multiselect("Type d'équipement", sorted(core.EQUIP.type.unique()))
            only = st.checkbox("Équipements en alerte seulement")
        t = last.groupby("equip").agg(reel=("kwh", "sum"), att=("attendu", "sum")).reindex(core.EQUIP.id)
        spark = last.pivot(index="ts", columns="equip", values="kwh")
        en_alerte = set(actives.equip)
        df = pd.DataFrame({
            "Équipement": [f"{i} · {n}" for i, n in zip(core.EQUIP.id, core.EQUIP.nom)],
            "Type": core.EQUIP.type.to_numpy(),
            "Tendance": [spark[e].tolist() for e in core.EQUIP.id],
            "Réel (kWh éq.)": t.reel.round(0).to_numpy(), "Attendu (kWh éq.)": t.att.round(0).to_numpy(),
            "Écart (%)": (100 * (t.reel - t.att) / t.att).round(1).to_numpy(),
            "État": ["● Alerte" if e in en_alerte else "● Normal" for e in core.EQUIP.id]})
        if q:
            df = df[df["Équipement"].str.contains(q, case=False, regex=False)]
        if types:
            df = df[df.Type.isin(types)]
        if only:
            df = df[df["État"] == "● Alerte"]
        col = lambda v: f"color:{RED};font-weight:600" if v > 0.5 else (f"color:{GREEN};font-weight:600" if v < -0.5 else "color:#6b7280")
        stt = lambda v: f"color:{ORANGE};font-weight:600" if "Alerte" in v else f"color:{GREEN};font-weight:600"
        st.dataframe(df.style.map(col, subset=["Écart (%)"]).map(stt, subset=["État"]), width="stretch", hide_index=True,
                     column_config={"Équipement": st.column_config.TextColumn(width="large"),
                                    "Type": st.column_config.TextColumn(width="medium"),
                                    "État": st.column_config.TextColumn(width="small"),
                                    "Tendance": st.column_config.LineChartColumn("Tendance 24 h", width="small"),
                                    "Écart (%)": st.column_config.NumberColumn(format="%+.1f %%"),
                                    "Réel (kWh éq.)": st.column_config.NumberColumn(format="%d"),
                                    "Attendu (kWh éq.)": st.column_config.NumberColumn(format="%d")})
    st.caption(NOTE)


def page_surveillance(D):
    mes, alertes = D["mes"], D["alertes"]
    last = mes[mes.ts >= ANOM_START]
    t = last.groupby("equip").agg(reel=("kwh", "sum"), att=("attendu", "sum")).reindex(core.EQUIP.id)
    t["ecart"] = 100 * (t.reel - t.att) / t.att
    t["etat"] = ["🟠 Alerte" if e in set(alertes[alertes.actif].equip) else "🟢 Normal" for e in t.index]
    t.insert(0, "Équipement", core.EQUIP.set_index("id").nom)
    t = t.rename(columns={"reel": "Réel 24 h (kWh éq.)", "att": "Attendu 24 h", "ecart": "Écart (%)", "etat": "État"})
    st.dataframe(t.round(1), width="stretch", column_config={
        "Écart (%)": st.column_config.NumberColumn(format="%+.1f %%")})
    eq = st.selectbox("Détail d'un équipement", list(core.EQUIP.id), index=list(core.EQUIP.id).index("C-02"))
    nb = st.radio("Fenêtre", ["24 h", "7 jours"], horizontal=True)
    since = ANOM_START if nb == "24 h" else END - pd.Timedelta(days=7)
    d = mes[(mes.equip == eq) & (mes.ts > since)]
    fig = go.Figure()
    fig.add_scatter(x=d.ts, y=d.kwh, name="Réelle", line=dict(color=TEAL, width=2))
    fig.add_scatter(x=d.ts, y=d.attendu, name="Attendue (Random Forest)", line=dict(color=GREY, dash="dash"))
    fig.update_layout(title=f"{equip_label(eq)} : consommation (kWh éq./h)")
    st.plotly_chart(layout(fig, 330), width="stretch")
    if core.EQ_TYPE[eq] == "Chaudière":
        fig = go.Figure(go.Scatter(x=d.ts, y=d.rendement, line=dict(color=ORANGE)))
        fig.update_layout(title="Rendement thermique (%)")
        st.plotly_chart(layout(fig, 260), width="stretch")
    st.caption(NOTE)


def page_anomalies(D):
    mes, meta = D["mes"], D["meta"]
    st.markdown("**Principe :** un Random Forest estime la consommation attendue de chaque équipement "
                "(heure, jour, température, charge traitée). Une Isolation Forest repère ensuite les écarts inhabituels. "
                "Une alerte n'est créée que si l'écart moyen sur 6 h dépasse le seuil minimal.")
    c1, c2 = st.columns(2)
    q = c1.slider("Sensibilité (quantile du seuil, en %)", 0.1, 5.0, 0.5, 0.1,
                  help="Plus la valeur est haute, plus on signale d'heures (et plus on risque de faux positifs).") / 100
    me = c2.slider("Écart minimal sur 6 h (%)", 0.0, 10.0, 3.0, 0.5) / 100
    m, thr = core.detect(mes, D["calib"], q, me)
    ep = core.episodes(m, meta["tarif"], meta["rend_base"])
    st.metric("Alertes générées sur les 7 derniers jours", len(ep))
    last = m[m.ts >= ANOM_START].copy()
    last["h"] = last.ts.dt.hour
    piv = last.pivot(index="equip", columns="h", values="ecart").reindex(core.EQUIP.id) * 100
    fig = go.Figure(go.Heatmap(z=piv.values, x=piv.columns, y=piv.index, zmin=-20, zmax=20, colorscale="RdBu_r",
                               colorbar=dict(title="Écart %")))
    fig.update_layout(title="Écart à la consommation attendue : dernières 24 h (heure × équipement)")
    st.plotly_chart(layout(fig, 480), width="stretch")
    if ep.empty:
        st.info("Aucune alerte avec ces réglages.")
    else:
        show = ep.assign(Équipement=ep.equip.map(equip_label), Début=ep.debut, Fin=ep.fin)[
            ["Équipement", "description", "Début", "Fin", "heures", "ecart_pct", "cout_fcfa"]]
        st.dataframe(show.rename(columns={"description": "Type", "heures": "Heures", "ecart_pct": "Écart moyen (%)",
                                          "cout_fcfa": "Surcoût (FCFA)"}).round({"Écart moyen (%)": 1, "Surcoût (FCFA)": 0}), width="stretch", hide_index=True)
    st.caption(f"Contrôle sur données synthétiques (3 anomalies injectées) : rappel {meta['rappel']:.0%}, "
               f"précision {meta['precision']:.0%} avec les réglages par défaut.")


def page_previsions(D):
    prev, mes, meta = D["prev"], D["mes"], D["meta"]
    tot = mes.groupby("ts").kwh.sum()
    pr = prev[prev.type == "prevision"]
    bt = prev[prev.type == "backtest"]
    fig = go.Figure()
    hist = tot[tot.index >= pr.ds.min() - pd.Timedelta(days=3)]
    fig.add_scatter(x=hist.index, y=hist.values, name="Réelle", line=dict(color=TEAL))
    fig.add_scatter(x=pr.ds, y=pr.yhat_upper, line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=pr.ds, y=pr.yhat_lower, fill="tonexty", fillcolor="rgba(245,184,92,.18)", line=dict(width=0),
                    name="Intervalle 80 %", hoverinfo="skip")
    fig.add_scatter(x=pr.ds, y=pr.yhat, name=f"Prévision ({meta['methode']})", line=dict(color=ORANGE, dash="dash"))
    fig.update_layout(title="Prévision de la consommation totale sur 72 h (kWh éq./h)")
    st.plotly_chart(layout(fig, 400), width="stretch")
    st.caption("Sur la première journée prévue, l'écart entre la courbe réelle et la prévision correspond aux anomalies du jour.")
    c = st.columns(3)
    c[0].markdown(kpi("Erreur moyenne (backtest 72 h)", f"{100 * meta['mape']:.1f} %", BLUE,
                      "MAPE sur 3 jours non vus"), unsafe_allow_html=True)
    day = pr.assign(jour=pr.ds.dt.date).groupby("jour").yhat.sum()
    c[1].markdown(kpi("Demain (prévu)", f"{fr(day.iloc[-2] / 1000, 1)} MWh éq.", TEAL), unsafe_allow_html=True)
    c[2].markdown(kpi("Coût prévu demain", f"{fr(day.iloc[-2] * meta['tarif'] / 1e6, 2)} M FCFA", ORANGE,
                      f"tarif simulé {fr(meta['tarif'], 1)} FCFA/kWh éq."), unsafe_allow_html=True)
    st.write("")
    bt = bt.assign(Réel=tot.reindex(bt.ds).to_numpy()).rename(columns={"ds": "Heure", "yhat": "Prévu"})
    st.dataframe(bt[["Heure", "Prévu", "Réel"]].round({"Prévu": 0, "Réel": 0}).tail(24), width="stretch", hide_index=True)
    st.caption("Dernières heures du backtest : le modèle est entraîné sur 56 jours, puis comparé aux 3 jours suivants.")


def page_reco(D):
    alertes, meta = D["alertes"], D["meta"]
    st.info("Aucune action n'est exécutée automatiquement : un technicien confirme ou rejette chaque alerte "
            "avant toute intervention sur le terrain.")
    for a in alertes.itertuples():
        with st.expander(f"{a.id} · {equip_label(a.equip)} · {a.description} ({alert_value(a)}) · {a.statut}",
                         expanded=(a.statut == "À valider")):
            st.write(f"Période : {a.debut:%d/%m %H:%M} → {a.fin:%H:%M} ({a.heures} h) · "
                     f"énergie en excès : {fr(a.kwh_exces, 0)} kWh éq. ≈ {fr(a.cout_fcfa, 0)} FCFA")
            st.markdown("**Actions correctives proposées**")
            for r in core.RECO[a.type]:
                st.markdown(f"- {r}")
            b = st.columns(3)
            if b[0].button("✅ Confirmer", key=f"c{a.id}"):
                core.set_statut(a.id, "Confirmée"); st.cache_data.clear(); st.rerun()
            if b[1].button("❌ Faux positif", key=f"f{a.id}"):
                core.set_statut(a.id, "Faux positif"); st.cache_data.clear(); st.rerun()
            if b[2].button("↩︎ Remettre à valider", key=f"r{a.id}"):
                core.set_statut(a.id, "À valider"); st.cache_data.clear(); st.rerun()
    mes = D["mes"]
    base = mes[mes.jour < core.CALIB_DAYS].copy()
    base["nuit"] = base.ts.dt.hour.between(1, 5)
    base["type"] = base.equip.map(core.EQ_TYPE)
    s = base.groupby(["type", "nuit"]).kwh.mean().unstack()
    s["Talon nocturne (%)"] = 100 * s[True] / s[False]
    st.subheader("Talon de consommation hors pointe")
    st.caption("Part de la consommation moyenne que l'on retrouve entre 1 h et 5 h : c'est la cible du scénario prudent (« réglage du talon air/vapeur »).")
    st.dataframe(s[["Talon nocturne (%)"]].round(0), width="stretch")


def page_eco(D):
    names = list(core.SCENARIOS)
    c = st.columns([2, 1, 1])
    sc = c[0].radio("Scénario du livrable", names + ["Personnalisé"], horizontal=True)
    g = core.SCENARIOS.get(sc) or c[0].slider("Gain brut (%)", 0.5, 10.0, 4.0, 0.5) / 100
    taux = c[1].number_input("Taux d'actualisation (%)", 0.0, 30.0, core.TAUX_ACTU * 100, 1.0,
                             help="Hypothèse du prototype, absente du livrable.") / 100
    hor = c[2].number_input("Horizon (ans)", 1, 10, core.HORIZON_ANS, 1, help="Hypothèse du prototype, absente du livrable.")
    e = core.economie(g, taux=taux, horizon=int(hor))
    k = st.columns(4)
    k[0].markdown(kpi("Économie brute / an", f"{fr(e['brut'])} M", TEAL, f"{g:.1%} de {fr(core.ASSIETTE_MFCFA, 0)} M FCFA"), unsafe_allow_html=True)
    k[1].markdown(kpi("Gain net / an", f"{fr(e['net'])} M", BLUE, "après OPEX 8 M FCFA/an"), unsafe_allow_html=True)
    k[2].markdown(kpi("Retour sur investissement", f"{fr(e['payback_mois'])} mois" if np.isfinite(e["payback_mois"]) else "n/a",
                      ORANGE, f"CAPEX {fr(core.CAPEX_MFCFA, 0)} M FCFA"), unsafe_allow_html=True)
    k[3].markdown(kpi(f"VAN sur {int(hor)} ans", f"{fr(e['van'])} M", TEAL, f"ROI cumulé {e['roi']:.0%}"), unsafe_allow_html=True)
    months = np.arange(0, int(hor) * 12 + 1)
    cum = -core.CAPEX_MFCFA + e["net"] / 12 * months
    fig = go.Figure(go.Scatter(x=months, y=cum, line=dict(color=TEAL, width=3), fill="tozeroy", fillcolor="rgba(53,184,214,.12)"))
    fig.add_hline(y=0, line_color=GREY, line_dash="dot")
    if np.isfinite(e["payback_mois"]) and e["payback_mois"] <= months[-1]:
        fig.add_vline(x=e["payback_mois"], line_color=ORANGE, annotation_text=f"Retour : {fr(e['payback_mois'])} mois")
    fig.update_layout(title="Flux cumulé (M FCFA, hors actualisation)", xaxis_title="Mois")
    st.plotly_chart(layout(fig, 340), width="stretch")
    st.subheader("Les trois scénarios du livrable")
    rows = []
    for n, gg in core.SCENARIOS.items():
        x = core.economie(gg)
        rows.append({"Scénario": n, "Gain brut": f"{gg:.1%}", "Économie brute/an (M FCFA)": x["brut"],
                     "Gain net/an (M FCFA)": x["net"], "Retour (mois)": round(x["payback_mois"], 1)})
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    st.caption("La décision d'investissement s'appuie sur le scénario prudent ; 5 % et 8 % restent des hypothèses exploratoires. "
               "L'assiette de 1 500 M FCFA/an est une simulation à confirmer par la SIR.")


def kpis_pilote(D, facteur: float) -> pd.DataFrame:
    mes, alertes = D["mes"], D["alertes"]
    last, base = mes[mes.ts >= ANOM_START], mes[mes.jour < core.CALIB_DAYS]
    sec = lambda d: d.kwh.sum() / (d.groupby("ts").debit.first().sum())
    sec_l, sec_b = sec(last), sec(base)
    enpi = 100 * (last.kwh.sum() - last.attendu.sum()) / last.attendu.sum()
    dispo = 100 * mes.valide.mean()
    fp, tot = int((alertes.statut == "Faux positif").sum()), len(alertes)
    kwh_an = core.ASSIETTE_MFCFA * 1e6 / D["meta"]["tarif"] * core.SCENARIOS["Prudent"]
    return pd.DataFrame([
        ["Consommation spécifique (SEC)", f"{fr(sec_l, 2)} kWh éq./t (ligne de base {fr(sec_b, 2)})", sg(100 * (sec_l / sec_b - 1)), "−3 % à −5 % vs ligne de base"],
        ["Écart à la ligne de base (EnPI)", "(réel − attendu) / attendu, 24 h", sg(enpi), "Dérive < 2 % sans alerte"],
        ["Disponibilité des données", "points valides / points attendus", f"{fr(dispo)} %", "≥ 98,5 %"],
        ["Faux positifs des alertes", "alertes non confirmées / total", f"{fp} / {tot}" + (f" ({100 * fp / tot:.0f} %)" if tot else ""), "< 15 %"],
        ["Émissions de CO₂ évitées (estimation)", f"économie prudente × {facteur:.2f} kgCO₂/kWh éq.", f"{fr(kwh_an * facteur / 1000, 0)} tCO₂/an", "Facteurs d'émission à documenter"],
        ["Rapports énergétiques automatisés", "rapport du jour généré par l'application", "Oui (voir ci-dessous)", "À fixer après la ligne de base"],
    ], columns=["Indicateur", "Calcul", "Valeur du jour", "Cible du pilote"])


def page_rapports(D):
    facteur = st.number_input("Facteur d'émission (kgCO₂ par kWh éq.)", 0.0, 1.5, 0.40, 0.05,
                              help="Valeur de démonstration : à remplacer par un facteur documenté.")
    k = kpis_pilote(D, facteur)
    st.dataframe(k, width="stretch", hide_index=True)
    alertes, meta = D["alertes"], D["meta"]
    eco = core.economie(core.SCENARIOS["Prudent"])
    lines = [f"# Rapport énergétique du {END:%d/%m/%Y} : SIR Energy Intelligence (démo)", "",
             "*Données fictives, non issues des installations de la SIR.*", "", "## Synthèse",
             f"- {len(alertes[alertes.actif])} alerte(s) sur les dernières 24 h ; tarif simulé {fr(meta['tarif'], 1)} FCFA/kWh éq.",
             f"- Scénario prudent (3 %) : gain net {fr(eco['net'])} M FCFA/an, retour {fr(eco['payback_mois'])} mois.", "",
             "## Alertes"]
    lines += [f"- {a.id} {equip_label(a.equip)} : {a.description} ({alert_value(a)}), "
              f"{a.debut:%H:%M}–{a.fin:%H:%M}, statut : {a.statut}" for a in alertes.itertuples()]
    lines += ["", "## KPI du pilote"] + [f"- {r['Indicateur']} : {r['Valeur du jour']} (cible : {r['Cible du pilote']})" for _, r in k.iterrows()]
    rapport = "\n".join(lines)
    st.subheader("Rapport du jour")
    st.markdown(rapport)
    csv = io.StringIO()
    alertes.to_csv(csv, index=False)
    c = st.columns(2)
    c[0].download_button("⬇️ Rapport (Markdown)", rapport, "rapport_energie.md", "text/markdown")
    c[1].download_button("⬇️ Alertes (CSV)", csv.getvalue(), "alertes.csv", "text/csv")


PAGES = {
    ":material/dashboard: Tableau de bord": page_dashboard,
    ":material/factory: Surveillance des équipements": page_surveillance,
    ":material/query_stats: Détection des anomalies": page_anomalies,
    ":material/show_chart: Prévisions énergétiques": page_previsions,
    ":material/lightbulb: Recommandations": page_reco,
    ":material/calculate: Analyse économique": page_eco,
    ":material/description: Rapports": page_rapports,
}

with st.sidebar:
    st.markdown(f'<div class="brand">{icon("zap", "#3b82f6", 22)} SIR Energy Intelligence</div>'
                '<div class="prof"><div class="av">SM</div><div><b>Équipe 2</b><small>Smart Minds · Pilote énergie</small></div></div>',
                unsafe_allow_html=True)
    start = PAGES_URL.get(st.query_params.get("p", ""), 0)
    page = st.radio("Navigation", list(PAGES), index=start, label_visibility="collapsed")
    st.divider()
    st.caption("🧪 Démo : données 100 % synthétiques.")
    if st.button("Régénérer les données"):
        core.build(log=lambda *_: None)
        st.cache_data.clear()
        st.rerun()

if page != list(PAGES)[0]:
    header(page.split(": ", 1)[1])
PAGES[page](data())
