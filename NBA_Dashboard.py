"""
╔══════════════════════════════════════════════════════════════╗
║        NBA OVER/UNDER ANALYTICS DASHBOARD — PRO v3          ║
║  + Alerta de Tendência/Streak                               ║
║  + Simulação Monte Carlo (10 000 iterações)                 ║
║  + Comparação entre Jogadores                               ║
╚══════════════════════════════════════════════════════════════╝
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import requests
import time
import warnings

warnings.filterwarnings("ignore")

# ══════════════════════════════════════════════════════════════
# UTILITÁRIO — TEMPORADA ATUAL (dinâmico)
# ══════════════════════════════════════════════════════════════

def get_temporada_atual() -> str:
    from datetime import date
    hoje = date.today()
    ano_ini = hoje.year if hoje.month >= 10 else hoje.year - 1
    return f"{ano_ini}-{str(ano_ini + 1)[-2:]}"

def get_temporada_anterior() -> str:
    atual = get_temporada_atual()
    ano_ini = int(atual.split("-")[0]) - 1
    return f"{ano_ini}-{str(ano_ini + 1)[-2:]}"

# ══════════════════════════════════════════════════════════════
# CONFIG
# ══════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="NBA OU Analytics PRO",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════
# ESTILOS
# ══════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;600;700&family=Source+Sans+3:wght@300;400;600&display=swap');

:root {
    --bg:        #080b10;
    --bg2:       #0e1219;
    --bg3:       #141922;
    --bg4:       #1b2030;
    --accent:    #00d4ff;
    --accent2:   #ff6b35;
    --green:     #00e676;
    --red:       #ff3d57;
    --yellow:    #ffd600;
    --purple:    #c084fc;
    --text:      #e8edf5;
    --muted:     #5a6478;
    --border:    rgba(255,255,255,0.06);
}

html, body, [class*="css"] {
    font-family: 'Source Sans 3', sans-serif;
    background: var(--bg) !important;
    color: var(--text);
}

section[data-testid="stSidebar"] {
    background: var(--bg2) !important;
    border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] * { color: var(--text) !important; }
section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stSlider label,
section[data-testid="stSidebar"] .stNumberInput label { color: var(--muted) !important; font-size: .8rem; }

.stSelectbox > div > div,
.stNumberInput > div > div > input,
.stTextInput > div > div > input {
    background: var(--bg3) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    border-radius: 8px !important;
}

.block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1400px; }

/* ─── Header ─── */
.dash-header {
    background: linear-gradient(135deg, var(--bg2) 0%, var(--bg3) 100%);
    border: 1px solid var(--border);
    border-top: 3px solid var(--accent);
    border-radius: 0 0 16px 16px;
    padding: 1.4rem 2rem;
    margin-bottom: 1.4rem;
    display: flex; align-items: center; gap: 1.5rem;
    position: relative; overflow: hidden;
}
.dash-header::after {
    content: ''; position: absolute;
    right: -60px; top: -60px;
    width: 200px; height: 200px;
    background: radial-gradient(circle, rgba(0,212,255,.08) 0%, transparent 70%);
}
.dash-header .ball { font-size: 3rem; line-height: 1; }
.dash-header h1 {
    font-family: 'Oswald', sans-serif;
    font-size: 2rem; font-weight: 700; margin: 0; letter-spacing: 1px;
}
.dash-header h1 em { color: var(--accent); font-style: normal; }
.dash-header .sub { font-size: .8rem; color: var(--muted); margin-top: .15rem; }
.player-tag { margin-left: auto; text-align: right; position: relative; z-index: 1; }
.player-tag .pname {
    font-family: 'Oswald', sans-serif;
    font-size: 1.6rem; font-weight: 700; color: var(--text); line-height: 1.1;
}
.player-tag .pinfo { font-size: .78rem; color: var(--muted); margin-top: .1rem; }

/* ─── Section título ─── */
.sec-title {
    font-family: 'Oswald', sans-serif;
    font-size: .85rem; font-weight: 500;
    letter-spacing: 2.5px; text-transform: uppercase;
    color: var(--muted); margin-bottom: .8rem;
    display: flex; align-items: center; gap: .4rem;
}
.sec-title .dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent); flex-shrink: 0; }

/* ─── Stat cards ─── */
.stat-card {
    flex: 1; min-width: 120px;
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 12px; padding: 1rem 1.2rem; transition: border-color .2s;
}
.stat-card:hover { border-color: rgba(0,212,255,.25); }
.stat-card .sc-label { font-size: .7rem; font-weight: 600; letter-spacing: 2px; text-transform: uppercase; color: var(--muted); margin-bottom: .2rem; }
.stat-card .sc-val { font-family: 'Oswald', sans-serif; font-size: 2.6rem; font-weight: 700; line-height: 1; color: var(--text); }
.stat-card .sc-sub { font-size: .72rem; color: var(--muted); margin-top: .15rem; }
.stat-card.c-pts  { border-bottom: 2px solid var(--accent2); }
.stat-card.c-reb  { border-bottom: 2px solid var(--accent); }
.stat-card.c-ast  { border-bottom: 2px solid var(--green); }
.stat-card.c-blk  { border-bottom: 2px solid var(--yellow); }
.stat-card.c-stl  { border-bottom: 2px solid #c084fc; }
.stat-card.c-fg   { border-bottom: 2px solid #fb923c; }
.stat-card.c-ts   { border-bottom: 2px solid #34d399; }
.stat-card.c-usg  { border-bottom: 2px solid #f472b6; }

/* ─── Context badges ─── */
.ctx-badge {
    display: inline-flex; align-items: center; gap: .3rem;
    padding: .2rem .7rem; border-radius: 20px;
    font-size: .72rem; font-weight: 700; letter-spacing: 1px;
    margin-right: .4rem; margin-bottom: .4rem;
}
.ctx-home  { background: rgba(0,212,255,.12); border: 1px solid rgba(0,212,255,.3); color: var(--accent); }
.ctx-away  { background: rgba(255,107,53,.12); border: 1px solid rgba(255,107,53,.3); color: var(--accent2); }
.ctx-rest  { background: rgba(0,230,118,.1); border: 1px solid rgba(0,230,118,.3); color: var(--green); }
.ctx-b2b   { background: rgba(255,61,87,.1); border: 1px solid rgba(255,61,87,.3); color: var(--red); }

/* ─── Over/Under card ─── */
.ou-card {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 14px; padding: 1.2rem 1.4rem; margin-bottom: 1rem;
}
.ou-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
.ou-stat-type { font-family: 'Oswald', sans-serif; font-size: 1rem; font-weight: 600; color: var(--accent); letter-spacing: 1px; }
.ou-linha { font-size: .8rem; color: var(--muted); }
.ou-bars { display: flex; gap: .6rem; align-items: flex-end; margin-bottom: .8rem; }
.ou-bar-wrap { flex: 1; }
.ou-bar-label { font-size: .7rem; font-weight: 700; letter-spacing: 1.5px; text-transform: uppercase; margin-bottom: .3rem; }
.ou-bar-bg { background: var(--bg4); border-radius: 6px; height: 44px; position: relative; overflow: hidden; }
.ou-bar-fill {
    position: absolute; left: 0; top: 0; bottom: 0; border-radius: 6px;
    display: flex; align-items: center; padding-left: .6rem;
    font-family: 'Oswald', sans-serif; font-size: 1.3rem; font-weight: 700;
}
.ou-bar-fill.over  { background: linear-gradient(90deg, rgba(0,230,118,.25), rgba(0,230,118,.1)); color: var(--green); }
.ou-bar-fill.under { background: linear-gradient(90deg, rgba(255,61,87,.22), rgba(255,61,87,.08)); color: var(--red); }

/* ─── Veredito ─── */
.verdict-box {
    border-radius: 10px; padding: .9rem 1.2rem;
    font-family: 'Oswald', sans-serif; font-size: 1.05rem; font-weight: 600;
    letter-spacing: .5px; display: flex; align-items: center; gap: .7rem; margin-top: .6rem;
}
.verdict-box.over-forte  { background: rgba(0,230,118,.12); border: 1px solid rgba(0,230,118,.35); color: var(--green); }
.verdict-box.under-forte { background: rgba(255,61,87,.1);  border: 1px solid rgba(255,61,87,.35);  color: var(--red); }
.verdict-box.equilibrado { background: rgba(255,214,0,.08);  border: 1px solid rgba(255,214,0,.3);   color: var(--yellow); }

/* ─── ML Projection (melhorado) ─── */
.ml-card {
    background: linear-gradient(135deg, #0d1220 0%, #121828 100%);
    border: 1px solid rgba(0,212,255,.3); border-radius: 14px;
    padding: 1.4rem 1.8rem; margin-bottom: 1.2rem;
    position: relative; overflow: hidden;
}
.ml-card::before {
    content: ''; position: absolute; inset: 0;
    background: radial-gradient(ellipse at 100% 0%, rgba(0,212,255,.07) 0%, transparent 60%);
}
.ml-card h3 {
    font-family: 'Oswald', sans-serif; font-size: 1rem; font-weight: 600;
    letter-spacing: 2.5px; text-transform: uppercase; color: var(--accent); margin: 0 0 1rem 0;
}
.ml-stats { display: flex; gap: 2rem; flex-wrap: wrap; position: relative; }
.ml-stat { text-align: center; }
.ml-stat .mv { font-family: 'Oswald', sans-serif; font-size: 2.8rem; font-weight: 700; line-height: 1; color: var(--text); }
.ml-stat .mv-ci { font-size: .72rem; color: var(--muted); margin-top: .1rem; letter-spacing: .5px; }
.ml-stat .ml-label { font-size: .68rem; font-weight: 600; letter-spacing: 2px; text-transform: uppercase; color: var(--muted); margin-top: .15rem; }
.ml-divider { width: 1px; background: var(--border); }
.ml-note { font-size: .74rem; color: var(--muted); line-height: 1.6; max-width: 200px; margin-left: auto; position: relative; align-self: center; }
.ml-badge {
    display: inline-block; background: rgba(0,212,255,.1); border: 1px solid rgba(0,212,255,.3);
    color: var(--accent); font-size: .65rem; font-weight: 700; letter-spacing: 1.5px;
    text-transform: uppercase; padding: .18rem .55rem; border-radius: 20px; margin-bottom: .7rem;
    margin-right: .4rem;
}
.ml-badge.xgb { background: rgba(192,132,252,.1); border-color: rgba(192,132,252,.3); color: var(--purple); }
.ml-models { display: flex; gap: 1.5rem; margin-top: .8rem; padding-top: .8rem; border-top: 1px solid var(--border); position: relative; }
.ml-model-block { text-align: center; }
.ml-model-name { font-size: .65rem; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; color: var(--muted); margin-bottom: .3rem; }
.ml-model-val { font-family: 'Oswald', sans-serif; font-size: 1.4rem; font-weight: 600; }
.ml-model-val.rf  { color: var(--accent); }
.ml-model-val.xgb { color: var(--purple); }

/* ─── Contexto Split card ─── */
.split-card {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 12px; padding: 1rem 1.2rem; margin-bottom: 1rem;
}
.split-row {
    display: flex; justify-content: space-between; align-items: center;
    padding: .35rem 0; border-bottom: 1px solid var(--border); font-size: .82rem;
}
.split-row:last-child { border-bottom: none; }
.split-row .sk { color: var(--muted); }
.split-row .sv { color: var(--text); font-weight: 600; }

/* ─── Adversário card ─── */
.adv-card { background: var(--bg2); border: 1px solid var(--border); border-radius: 14px; padding: 1.2rem 1.4rem; margin-bottom: 1rem; }
.adv-title { font-family: 'Oswald', sans-serif; font-size: 1rem; font-weight: 600; letter-spacing: 1px; color: var(--accent2); margin-bottom: .8rem; }
.adv-row { display: flex; justify-content: space-between; align-items: center; padding: .45rem 0; border-bottom: 1px solid var(--border); font-size: .83rem; }
.adv-row:last-child { border-bottom: none; }
.adv-row .ak { color: var(--muted); }
.adv-row .av { color: var(--text); font-weight: 600; }

/* ─── Tabela ─── */
.stDataFrame { border-radius: 10px !important; overflow: hidden; }

/* ─── Botão ─── */
.stButton > button {
    background: linear-gradient(135deg, var(--accent), #0099cc) !important;
    color: #000 !important; font-family: 'Oswald', sans-serif !important;
    font-weight: 700 !important; letter-spacing: 1.5px !important;
    font-size: .85rem !important; border: none !important;
    border-radius: 8px !important; padding: .55rem 1.5rem !important;
    transition: opacity .2s !important;
}
.stButton > button:hover { opacity: .85 !important; }

hr { border-color: var(--border) !important; margin: 1.2rem 0 !important; }

.stTabs [data-baseweb="tab-list"] { background: var(--bg2) !important; border-radius: 10px; gap: .2rem; }
.stTabs [data-baseweb="tab"] {
    background: transparent !important; color: var(--muted) !important;
    font-family: 'Oswald', sans-serif !important; font-size: .85rem !important;
    letter-spacing: 1px !important; border-radius: 8px !important;
}
.stTabs [aria-selected="true"] {
    background: var(--bg3) !important; color: var(--accent) !important;
    border-bottom: 2px solid var(--accent) !important;
}

/* ─── Score de Confiança ─── */
.score-card {
    border-radius: 16px; padding: 1.4rem 1.8rem;
    margin-bottom: 1.4rem; position: relative; overflow: hidden;
    border: 1px solid var(--border);
}
.score-card.over-forte   { background: linear-gradient(135deg, #071a10 0%, #0c2018 100%); border-color: rgba(0,230,118,.35); }
.score-card.over-mod     { background: linear-gradient(135deg, #091a12 0%, #0d2015 100%); border-color: rgba(0,230,118,.2); }
.score-card.over-leve    { background: linear-gradient(135deg, #0e1a10 0%, #121e14 100%); border-color: rgba(0,230,118,.12); }
.score-card.equilibrado  { background: linear-gradient(135deg, #151209 0%, #1a1608 100%); border-color: rgba(255,214,0,.2); }
.score-card.under-leve   { background: linear-gradient(135deg, #1a0c0c 0%, #1e0f0f 100%); border-color: rgba(255,61,87,.12); }
.score-card.under-mod    { background: linear-gradient(135deg, #1a0909 0%, #1e0c0c 100%); border-color: rgba(255,61,87,.25); }
.score-card.under-forte  { background: linear-gradient(135deg, #1c0707 0%, #220a0a 100%); border-color: rgba(255,61,87,.4); }
.score-card::before {
    content: ''; position: absolute; inset: 0;
    background: radial-gradient(ellipse at 0% 50%, var(--score-glow, rgba(0,230,118,.06)) 0%, transparent 65%);
}
.score-header {
    display: flex; align-items: center; gap: 1.5rem;
    position: relative; margin-bottom: 1.2rem;
}
.score-dial {
    position: relative; width: 100px; height: 100px; flex-shrink: 0;
}
.score-dial svg { width: 100px; height: 100px; transform: rotate(-90deg); }
.score-dial .dial-bg  { fill: none; stroke: rgba(255,255,255,.07); stroke-width: 8; }
.score-dial .dial-arc { fill: none; stroke-width: 8; stroke-linecap: round; transition: stroke-dashoffset .8s ease; }
.score-dial .dial-num {
    position: absolute; inset: 0;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    font-family: 'Oswald', sans-serif;
}
.score-dial .dial-num .sn { font-size: 1.9rem; font-weight: 700; line-height: 1; }
.score-dial .dial-num .sl { font-size: .55rem; font-weight: 600; letter-spacing: 2px; color: var(--muted); margin-top: .1rem; }
.score-meta { flex: 1; }
.score-meta .sm-label {
    font-family: 'Oswald', sans-serif; font-size: .78rem; font-weight: 500;
    letter-spacing: 2.5px; text-transform: uppercase; color: var(--muted); margin-bottom: .3rem;
}
.score-meta .sm-verdict {
    font-family: 'Oswald', sans-serif; font-size: 1.5rem; font-weight: 700; line-height: 1.1;
    margin-bottom: .5rem;
}
.score-meta .sm-sub { font-size: .78rem; color: var(--muted); line-height: 1.6; }
.score-breakdown {
    display: grid; grid-template-columns: repeat(5, 1fr);
    gap: .6rem; position: relative; margin-top: .4rem;
}
.score-factor {
    background: rgba(255,255,255,.04); border: 1px solid var(--border);
    border-radius: 10px; padding: .7rem .6rem; text-align: center;
}
.score-factor .sf-icon { font-size: 1.1rem; margin-bottom: .2rem; }
.score-factor .sf-name {
    font-size: .6rem; font-weight: 700; letter-spacing: 1.5px;
    text-transform: uppercase; color: var(--muted); margin-bottom: .3rem;
}
.score-factor .sf-bar-bg {
    background: rgba(255,255,255,.06); border-radius: 4px;
    height: 5px; margin: .3rem 0;
}
.score-factor .sf-bar-fill { height: 5px; border-radius: 4px; }
.score-factor .sf-pts {
    font-family: 'Oswald', sans-serif; font-size: .95rem; font-weight: 700;
}
.score-factor .sf-max { font-size: .58rem; color: var(--muted); }
.score-streak {
    display: flex; gap: .3rem; align-items: center;
    margin-top: .8rem; padding-top: .8rem;
    border-top: 1px solid var(--border); position: relative;
}
.score-streak .ss-label {
    font-size: .65rem; font-weight: 700; letter-spacing: 2px;
    text-transform: uppercase; color: var(--muted); margin-right: .4rem;
}
.streak-dot {
    width: 22px; height: 22px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: .65rem; font-weight: 700;
}
.streak-dot.over  { background: rgba(0,230,118,.2); color: var(--green); border: 1px solid rgba(0,230,118,.4); }
.streak-dot.under { background: rgba(255,61,87,.15); color: var(--red); border: 1px solid rgba(255,61,87,.3); }
.streak-dot.old   { opacity: .45; }

/* ─── Alertas de Tendência ─── */
.alert-strip { display: flex; flex-direction: column; gap: .5rem; margin-bottom: 1.2rem; }
.alert-box {
    display: flex; align-items: center; gap: .9rem;
    border-radius: 10px; padding: .75rem 1.1rem;
    font-size: .83rem; border: 1px solid transparent;
}
.alert-box .al-icon { font-size: 1.3rem; flex-shrink: 0; }
.alert-box .al-title { font-family: 'Oswald', sans-serif; font-size: .9rem; font-weight: 600; letter-spacing: .5px; }
.alert-box .al-desc  { font-size: .75rem; color: rgba(255,255,255,.55); margin-top: .05rem; }
.alert-box.hot   { background: rgba(0,230,118,.09);  border-color: rgba(0,230,118,.3);  color: var(--green); }
.alert-box.cold  { background: rgba(255,61,87,.09);  border-color: rgba(255,61,87,.3);  color: var(--red); }
.alert-box.rise  { background: rgba(0,212,255,.09);  border-color: rgba(0,212,255,.3);  color: var(--accent); }
.alert-box.fall  { background: rgba(255,107,53,.09); border-color: rgba(255,107,53,.3); color: var(--accent2); }
.alert-box.info  { background: rgba(255,214,0,.07);  border-color: rgba(255,214,0,.25); color: var(--yellow); }

/* ─── Monte Carlo ─── */
.mc-summary {
    display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 1rem;
}
.mc-stat {
    flex: 1; min-width: 110px;
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 10px; padding: .8rem 1rem; text-align: center;
}
.mc-stat .mc-val  { font-family: 'Oswald', sans-serif; font-size: 2rem; font-weight: 700; color: var(--text); line-height: 1; }
.mc-stat .mc-label { font-size: .68rem; font-weight: 600; letter-spacing: 1.8px; text-transform: uppercase; color: var(--muted); margin-top: .2rem; }

/* ─── Comparação ─── */
.cmp-header {
    display: flex; gap: 1rem; align-items: stretch;
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 12px; padding: 1rem 1.4rem; margin-bottom: 1rem;
}
.cmp-player { flex: 1; }
.cmp-player .cp-name { font-family: 'Oswald', sans-serif; font-size: 1.3rem; font-weight: 700; }
.cmp-player .cp-info { font-size: .75rem; color: var(--muted); margin-top: .1rem; }
.cmp-vs { align-self: center; font-family: 'Oswald', sans-serif; font-size: 1.2rem; font-weight: 700; color: var(--muted); padding: 0 .5rem; }
.cmp-stat-row {
    display: flex; align-items: center; padding: .4rem 0;
    border-bottom: 1px solid var(--border); font-size: .82rem;
}
.cmp-stat-row:last-child { border-bottom: none; }
.cmp-stat-row .cr-label { flex: 1; color: var(--muted); font-size: .75rem; letter-spacing: .5px; }
.cmp-stat-row .cr-v1    { flex: 1; text-align: right; font-weight: 700; padding-right: 1rem; }
.cmp-stat-row .cr-v2    { flex: 1; text-align: left;  font-weight: 700; padding-left: 1rem; }
.cmp-stat-row .cr-bar   { flex: 2; display: flex; align-items: center; gap: 3px; height: 10px; }
.bar-seg1 { height: 8px; border-radius: 4px 0 0 4px; background: var(--accent); }
.bar-seg2 { height: 8px; border-radius: 0 4px 4px 0; background: var(--accent2); }

/* ─── Odds em Tempo Real ─── */
.odds-card {
    background: linear-gradient(135deg, #0a0f1a 0%, #0e1525 100%);
    border: 1px solid rgba(0,212,255,.25);
    border-radius: 14px; padding: 1.3rem 1.6rem; margin-bottom: 1.2rem;
    position: relative; overflow: hidden;
}
.odds-card::before {
    content: ''; position: absolute; inset: 0;
    background: radial-gradient(ellipse at 0% 100%, rgba(0,212,255,.06) 0%, transparent 60%);
    pointer-events: none;
}
.odds-header {
    display: flex; justify-content: space-between; align-items: flex-start;
    margin-bottom: 1rem; position: relative;
}
.odds-title {
    font-family: 'Oswald', sans-serif; font-size: 1rem; font-weight: 600;
    letter-spacing: 2px; text-transform: uppercase; color: var(--accent);
}
.odds-meta { font-size: .72rem; color: var(--muted); margin-top: .2rem; }
.odds-live-badge {
    display: inline-flex; align-items: center; gap: .3rem;
    background: rgba(0,230,118,.12); border: 1px solid rgba(0,230,118,.3);
    color: var(--green); font-size: .65rem; font-weight: 700;
    letter-spacing: 1.5px; text-transform: uppercase;
    padding: .2rem .6rem; border-radius: 20px;
}
.odds-live-badge::before {
    content: ''; width: 6px; height: 6px; border-radius: 50%;
    background: var(--green); animation: pulse-dot 1.4s infinite;
}
@keyframes pulse-dot {
    0%, 100% { opacity: 1; } 50% { opacity: .3; }
}
.odds-grid { display: flex; gap: .8rem; flex-wrap: wrap; margin-bottom: 1rem; }
.odds-book {
    flex: 1; min-width: 130px;
    background: var(--bg3); border: 1px solid var(--border);
    border-radius: 10px; padding: .8rem 1rem;
    transition: border-color .2s;
}
.odds-book:hover { border-color: rgba(0,212,255,.3); }
.odds-book .ob-name {
    font-size: .65rem; font-weight: 700; letter-spacing: 2px;
    text-transform: uppercase; color: var(--muted); margin-bottom: .4rem;
}
.odds-book .ob-line {
    font-family: 'Oswald', sans-serif; font-size: 1.5rem; font-weight: 700;
    color: var(--text); line-height: 1;
}
.odds-book .ob-prices {
    display: flex; gap: .5rem; margin-top: .3rem; flex-wrap: wrap;
}
.odds-book .ob-over  {
    font-size: .75rem; font-weight: 700; padding: .15rem .45rem;
    border-radius: 4px; background: rgba(0,230,118,.12);
    color: var(--green); border: 1px solid rgba(0,230,118,.25);
}
.odds-book .ob-under {
    font-size: .75rem; font-weight: 700; padding: .15rem .45rem;
    border-radius: 4px; background: rgba(255,61,87,.1);
    color: var(--red); border: 1px solid rgba(255,61,87,.2);
}
.odds-book.best-over  { border-color: rgba(0,230,118,.5) !important; }
.odds-book.best-under { border-color: rgba(255,61,87,.4) !important; }
.odds-book .ob-decimal {
    font-size: .65rem; color: var(--muted);
    margin-top: .25rem; letter-spacing: .3px;
}
.odds-book .ob-decimal span {
    color: var(--text); font-weight: 600;
}
/* Toggle formato */
.fmt-toggle {
    display: inline-flex; gap: .3rem;
    background: var(--bg3); border: 1px solid var(--border);
    border-radius: 20px; padding: .2rem .3rem;
    margin-bottom: .8rem;
}
.fmt-btn {
    font-size: .7rem; font-weight: 700; letter-spacing: 1px;
    padding: .2rem .7rem; border-radius: 20px; cursor: pointer;
    border: none; background: transparent; color: var(--muted);
    transition: all .15s;
}
.fmt-btn.active {
    background: var(--accent); color: #000;
}

/* EV */
.ev-row {
    display: flex; gap: .8rem; flex-wrap: wrap; margin-top: .6rem;
}
.ev-box {
    flex: 1; min-width: 140px; border-radius: 10px;
    padding: .7rem 1rem; text-align: center;
}
.ev-box.positive { background: rgba(0,230,118,.1); border: 1px solid rgba(0,230,118,.3); }
.ev-box.negative { background: rgba(255,61,87,.08); border: 1px solid rgba(255,61,87,.25); }
.ev-box.neutral  { background: rgba(255,214,0,.08); border: 1px solid rgba(255,214,0,.2); }
.ev-box .ev-val  {
    font-family: 'Oswald', sans-serif; font-size: 1.6rem; font-weight: 700; line-height: 1;
}
.ev-box .ev-label { font-size: .65rem; font-weight: 600; letter-spacing: 2px;
    text-transform: uppercase; color: var(--muted); margin-top: .2rem; }
.ev-box.positive .ev-val { color: var(--green); }
.ev-box.negative .ev-val { color: var(--red); }
.ev-box.neutral  .ev-val { color: var(--yellow); }

.odds-no-key {
    background: var(--bg2); border: 1px dashed rgba(255,255,255,.12);
    border-radius: 12px; padding: 1.2rem 1.5rem; text-align: center;
    color: var(--muted); font-size: .85rem; margin-bottom: 1.2rem;
}
.odds-no-key a { color: var(--accent); text-decoration: none; }
.odds-no-key code {
    background: var(--bg3); padding: .1rem .4rem;
    border-radius: 4px; font-size: .8rem; color: var(--text);
}

/* ─── Estilo de Jogo ─── */
.estilo-card {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 14px; padding: 1.2rem 1.4rem; margin-bottom: 1rem;
}
.estilo-badge {
    display: inline-flex; align-items: center; gap: .4rem;
    border-radius: 8px; padding: .35rem .9rem; margin-bottom: .6rem;
    font-family: 'Oswald', sans-serif; font-size: .9rem; font-weight: 600;
    letter-spacing: .5px;
}
.estilo-bar-row { display: flex; align-items: center; gap: .6rem; margin-bottom: .35rem; }
.estilo-bar-label { font-size: .72rem; color: var(--muted); width: 120px; flex-shrink: 0; }
.estilo-bar-bg { flex: 1; background: var(--bg4); border-radius: 4px; height: 8px; }
.estilo-bar-fill { height: 8px; border-radius: 4px; }
.estilo-bar-pct { font-size: .72rem; font-weight: 700; width: 32px; text-align: right; }

/* ─── Matchup / Vulnerabilidade ─── */
.matchup-card {
    border-radius: 14px; padding: 1.2rem 1.4rem; margin-bottom: 1rem;
    border: 1px solid var(--border);
}
.matchup-row {
    display: flex; align-items: center; gap: .8rem;
    padding: .45rem 0; border-bottom: 1px solid var(--border); font-size: .83rem;
}
.matchup-row:last-child { border-bottom: none; }
.matchup-icon { font-size: 1.1rem; flex-shrink: 0; }
.matchup-label { flex: 1; color: var(--muted); font-size: .78rem; }
.matchup-val { font-weight: 600; }
.matchup-tag {
    font-size: .65rem; font-weight: 700; letter-spacing: 1px;
    text-transform: uppercase; padding: .12rem .55rem;
    border-radius: 20px; white-space: nowrap;
}
.vantagem-banner {
    border-radius: 10px; padding: .9rem 1.2rem; margin-top: .7rem;
    font-family: 'Oswald', sans-serif; font-size: 1rem; font-weight: 600;
    letter-spacing: .5px; display: flex; align-items: center; gap: .7rem;
}
.vantagem-banner.alta  { background: rgba(0,230,118,.12); border:1px solid rgba(0,230,118,.35); color: var(--green); }
.vantagem-banner.media { background: rgba(255,214,0,.08);  border:1px solid rgba(255,214,0,.3);  color: var(--yellow); }
.vantagem-banner.baixa { background: rgba(255,61,87,.09);  border:1px solid rgba(255,61,87,.3);  color: var(--red); }

/* ─── Pace ─── */
.pace-row { display: flex; gap: .8rem; flex-wrap: wrap; margin-top: .5rem; }
.pace-stat {
    flex: 1; min-width: 90px; text-align: center;
    background: var(--bg3); border: 1px solid var(--border);
    border-radius: 10px; padding: .7rem .8rem;
}
.pace-stat .pv { font-family: 'Oswald', sans-serif; font-size: 1.6rem; font-weight: 700; line-height: 1; }
.pace-stat .pl { font-size: .65rem; font-weight: 600; letter-spacing: 2px; text-transform: uppercase; color: var(--muted); margin-top: .2rem; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# JOGADORES — carregamento dinâmico via nba_api
# ══════════════════════════════════════════════════════════════

# Fallback com jogadores populares caso a API esteja offline
_PLAYERS_FALLBACK = {
    "Alperen Sengun":            1630578,
    "Anthony Edwards":           1630162,
    "Bam Adebayo":               1628389,
    "Brandon Ingram":            1627742,
    "Cade Cunningham":           1630595,
    "Cooper Flagg":              1642843,
    "Darius Garland":            1629636,
    "De'Aaron Fox":              1628368,
    "DeMar DeRozan":             201942,
    "Devin Booker":              1626164,
    "Deni Avdija":               1630166,
    "Desmond Bane":              1630217,
    "Donovan Mitchell":          1628378,
    "Draymond Green":            203110,
    "Evan Mobley":               1630596,
    "Giannis Antetokounmpo":     203507,
    "Ja Morant":                 1629630,
    "Jalen Brunson":             1628973,
    "Jalen Johnson":             1631108,
    "James Harden":              201935,
    "Jaylen Brown":              1627759,
    "Jayson Tatum":              1628369,
    "Jimmy Butler":              202710,
    "Julius Randle":             203944,
    "Karl-Anthony Towns":        1626157,
    "Kawhi Leonard":             202695,
    "Kevin Durant":              201142,
    "Klay Thompson":             202691,
    "Kyrie Irving":              202681,
    "LaMelo Ball":               1630163,
    "Lauri Markkanen":           1628374,
    "LeBron James":              2544,
    "Luka Doncic":               1629029,
    "Michael Porter Jr.":        1629008,
    "Nikola Jokic":              203999,
    "Paolo Banchero":            1631094,
    "Pascal Siakam":             1627783,
    "Scottie Barnes":            1630567,
    "Shai Gilgeous-Alexander":   1628983,
    "Stephen Curry":             201939,
    "Trae Young":                1629028,
    "Tyler Herro":               1629639,
    "Tyrese Maxey":              1630178,
    "Victor Wembanyama":         1641705,
    "Zion Williamson":           1629627,
}


@st.cache_data(ttl=86400, show_spinner=False)
def _carregar_todos_jogadores() -> dict:
    """
    Carrega todos os jogadores ativos da NBA via nba_api.
    Cache de 24h. Retorna {nome: player_id} ordenado alfabeticamente.
    """
    try:
        from nba_api.stats.static import players as nba_players
        ativos = nba_players.get_active_players()
        if not ativos:
            return _PLAYERS_FALLBACK
        resultado = {
            p["full_name"]: p["id"]
            for p in ativos
        }
        return dict(sorted(resultado.items()))
    except Exception:
        return _PLAYERS_FALLBACK


# Dicionário global — carregado uma vez, cacheado por 24h
PLAYERS_CURADOS = _carregar_todos_jogadores()


# ══════════════════════════════════════════════════════════════
# SESSÃO HTTP
# ══════════════════════════════════════════════════════════════
def get_session():
    s = requests.Session()
    s.headers.update({
        "Host": "stats.nba.com",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "x-nba-stats-origin": "stats",
        "x-nba-stats-token":  "true",
        "Referer": "https://www.nba.com/",
        "Origin": "https://www.nba.com",
        "Connection": "keep-alive",
    })
    return s


def testar_conexao_nba() -> tuple[bool, str]:
    """Testa se stats.nba.com está acessível."""
    try:
        r = requests.get(
            "https://stats.nba.com/stats/commonallplayers"
            "?LeagueID=00&Season=2024-25&IsOnlyCurrentSeason=1",
            headers={
                "Host":                 "stats.nba.com",
                "User-Agent":           "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "x-nba-stats-origin":   "stats",
                "x-nba-stats-token":    "true",
                "Referer":              "https://www.nba.com/",
                "Origin":               "https://www.nba.com",
            },
            timeout=10,
        )
        if r.status_code == 200:
            return True, "OK"
        return False, f"HTTP {r.status_code}"
    except requests.exceptions.ConnectionError:
        return False, "Sem conexão com stats.nba.com"
    except requests.exceptions.Timeout:
        return False, "Timeout — servidor lento"
    except Exception as e:
        return False, str(e)


# ══════════════════════════════════════════════════════════════
# BUSCA DE DADOS
# ══════════════════════════════════════════════════════════════

@st.cache_data(ttl=1800, show_spinner=False)
def buscar_todas_temporadas(player_id: int, temporadas: list) -> pd.DataFrame:
    """
    Combina game logs de múltiplas temporadas com headers anti-bloqueio
    e até 3 tentativas por temporada.
    """
    from nba_api.stats.endpoints import playergamelog
    import nba_api.stats.endpoints as ep

    # Injeta headers na sessão da nba_api para evitar bloqueios
    _HEADERS = {
        "Host":             "stats.nba.com",
        "User-Agent":       (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        ),
        "Accept":           "application/json, text/plain, */*",
        "Accept-Language":  "en-US,en;q=0.9",
        "Accept-Encoding":  "gzip, deflate, br",
        "x-nba-stats-origin": "stats",
        "x-nba-stats-token":  "true",
        "Referer":          "https://www.nba.com/",
        "Origin":           "https://www.nba.com",
        "Connection":       "keep-alive",
    }

    frames = []
    for temp in temporadas:
        df = pd.DataFrame()
        for tentativa in range(3):          # até 3 tentativas
            try:
                time.sleep(1.0 + tentativa * 0.5)   # espera progressiva
                req = playergamelog.PlayerGameLog(
                    player_id=str(player_id),
                    season=temp,
                    timeout=60,
                    headers=_HEADERS,
                )
                df = req.get_data_frames()[0]
                if not df.empty:
                    break
            except Exception:
                try:
                    # Fallback sem headers customizados
                    time.sleep(1.5 + tentativa)
                    req = playergamelog.PlayerGameLog(
                        player_id=str(player_id),
                        season=temp,
                        timeout=60,
                    )
                    df = req.get_data_frames()[0]
                    if not df.empty:
                        break
                except Exception:
                    continue

        if not df.empty:
            df["SEASON"] = temp
            frames.append(df)

    if not frames:
        return pd.DataFrame()

    combined = pd.concat(frames, ignore_index=True)
    combined["GAME_DATE"] = pd.to_datetime(combined["GAME_DATE"])
    combined = combined.sort_values("GAME_DATE").reset_index(drop=True)

    # ── Colunas derivadas ──────────────────────────────────────
    # Home/Away a partir do MATCHUP ("vs." = casa, "@" = fora)
    combined["HOME"] = combined["MATCHUP"].apply(
        lambda x: 1 if "vs." in str(x) else 0
    )

    # Dias de descanso
    combined["REST_DAYS"] = (
        combined["GAME_DATE"].diff().dt.days.fillna(3).clip(upper=10).astype(int)
    )
    combined["B2B"] = (combined["REST_DAYS"] <= 1).astype(int)

    # True Shooting %: PTS / (2 * (FGA + 0.44 * FTA))
    if all(c in combined.columns for c in ["PTS", "FGA", "FTA"]):
        denom = 2 * (combined["FGA"] + 0.44 * combined["FTA"])
        combined["TS_PCT"] = np.where(denom > 0, combined["PTS"] / denom, 0).round(3)
    else:
        combined["TS_PCT"] = 0.0

    # Fantasy points: PTS + 1.2*REB + 1.5*AST + 3*BLK + 3*STL - TOV
    for c in ["PTS", "REB", "AST", "BLK", "STL", "TOV"]:
        if c not in combined.columns:
            combined[c] = 0
    combined["FANTASY_PTS"] = (
        combined["PTS"]
        + 1.2 * combined["REB"]
        + 1.5 * combined["AST"]
        + 3.0 * combined["BLK"]
        + 3.0 * combined["STL"]
        - combined["TOV"]
    ).round(1)

    return combined


@st.cache_data(ttl=1800, show_spinner=False)
def buscar_info_jogador(player_id: int):
    from nba_api.stats.endpoints import commonplayerinfo
    time.sleep(0.4)
    try:
        info = commonplayerinfo.CommonPlayerInfo(player_id=str(player_id))
        return info.get_data_frames()[0].iloc[0]
    except Exception:
        return None


@st.cache_data(ttl=1800, show_spinner=False)
def buscar_usage_rate(player_id: int, season: str = None) -> dict:
    """Busca Usage Rate e estatísticas avançadas via PlayerDashboard."""
    if season is None:
        season = get_temporada_atual()
    from nba_api.stats.endpoints import playerdashboardbygeneralsplits
    time.sleep(0.8)
    try:
        dash = playerdashboardbygeneralsplits.PlayerDashboardByGeneralSplits(
            player_id=str(player_id),
            season=season,
            per_mode_simple="PerGame",
            timeout=30,
        )
        df = dash.get_data_frames()[0]
        if df.empty:
            return {}
        row = df.iloc[0]
        return {
            "usg_pct":  round(float(row.get("USG_PCT", 0)) * 100, 1),
            "pace":     round(float(row.get("PACE", 0)), 1) if "PACE" in row.index else None,
            "pie":      round(float(row.get("PIE", 0)) * 100, 1) if "PIE" in row.index else None,
        }
    except Exception:
        return {}


@st.cache_data(ttl=3600, show_spinner=False)
def buscar_stats_avancadas(player_id: int, season: str = None) -> dict:
    """
    Busca stats avançadas do jogador via PlayerDashboardByGeneralSplits
    e LeagueDashPlayerStats (para Usage Rate, Pace, PIE, 3PA, drives).
    Inclui classificação automática do estilo de jogo.
    """
    if season is None:
        season = get_temporada_atual()
    from nba_api.stats.endpoints import (
        playerdashboardbygeneralsplits,
        leaguedashplayerstats,
    )

    resultado = {"usg_pct": None, "pace": None, "pie": None}

    # ── Dashboard geral (Usage, Pace, PIE) ─────────────────
    try:
        time.sleep(0.6)
        dash = playerdashboardbygeneralsplits.PlayerDashboardByGeneralSplits(
            player_id=str(player_id),
            season=season,
            per_mode_simple="PerGame",
            timeout=30,
        )
        df0 = dash.get_data_frames()[0]
        if not df0.empty:
            r = df0.iloc[0]
            resultado["usg_pct"] = round(float(r.get("USG_PCT", 0)) * 100, 1)
            if "PACE" in r.index:
                resultado["pace"] = round(float(r.get("PACE", 0)), 1)
            if "PIE" in r.index:
                resultado["pie"] = round(float(r.get("PIE", 0)) * 100, 1)
    except Exception:
        pass

    # ── Stats avançadas da liga (para classificar estilo) ───
    try:
        time.sleep(0.6)
        adv = leaguedashplayerstats.LeagueDashPlayerStats(
            season=season,
            measure_type_simple="Advanced",
            per_mode_simple="PerGame",
            timeout=30,
        )
        df_adv = adv.get_data_frames()[0]
        row = df_adv[df_adv["PLAYER_ID"] == player_id]
        if not row.empty:
            r = row.iloc[0]
            resultado["off_rating"]  = round(float(r.get("OFF_RATING", 0)), 1)
            resultado["def_rating"]  = round(float(r.get("DEF_RATING", 0)), 1)
            resultado["net_rating"]  = round(float(r.get("NET_RATING", 0)), 1)
            resultado["ast_pct"]     = round(float(r.get("AST_PCT", 0)) * 100, 1)
            resultado["ast_to"]      = round(float(r.get("AST_TO", 0)), 2)
            resultado["usg_adv"]     = round(float(r.get("USG_PCT", 0)) * 100, 1)
            resultado["pace_adv"]    = round(float(r.get("PACE", 0)), 1) if "PACE" in r.index else None
    except Exception:
        pass

    # ── Stats de shooting (para estilo de jogo) ─────────────
    try:
        time.sleep(0.6)
        base = leaguedashplayerstats.LeagueDashPlayerStats(
            season=season,
            measure_type_simple="Base",
            per_mode_simple="PerGame",
            timeout=30,
        )
        df_base = base.get_data_frames()[0]
        row = df_base[df_base["PLAYER_ID"] == player_id]
        if not row.empty:
            r = row.iloc[0]
            resultado["fg3a_pg"]  = round(float(r.get("FG3A", 0)), 1)
            resultado["fg2a_pg"]  = round(float(r.get("FGA", 0)) - float(r.get("FG3A", 0)), 1)
            resultado["fta_pg"]   = round(float(r.get("FTA", 0)), 1)
            resultado["ast_pg"]   = round(float(r.get("AST", 0)), 1)
            resultado["tov_pg"]   = round(float(r.get("TOV", 0)), 1)
            resultado["reb_pg"]   = round(float(r.get("REB", 0)), 1)
            resultado["pts_pg"]   = round(float(r.get("PTS", 0)), 1)
            resultado["fg3_pct"]  = round(float(r.get("FG3_PCT", 0)) * 100, 1)
            resultado["fg_pct"]   = round(float(r.get("FG_PCT", 0)) * 100, 1)
    except Exception:
        pass

    # ── Classificação de estilo ──────────────────────────────
    resultado["estilo"] = _classificar_estilo(resultado)
    return resultado


def _classificar_estilo(stats: dict) -> dict:
    """
    Classifica o estilo de jogo em categorias com scores.
    Retorna: tipo_primario, tipo_secundario, scores, descrição.
    """
    fg3a  = stats.get("fg3a_pg", 0) or 0
    fg2a  = stats.get("fg2a_pg", 0) or 0
    fta   = stats.get("fta_pg",  0) or 0
    ast   = stats.get("ast_pg",  0) or 0
    reb   = stats.get("reb_pg",  0) or 0
    pts   = stats.get("pts_pg",  0) or 0
    usg   = stats.get("usg_pct", 20) or 20

    total_fga = fg3a + fg2a
    pct_3 = fg3a / max(total_fga, 1)
    pct_2 = fg2a / max(total_fga, 1)

    scores = {}

    # Atirador de perímetro (muitos 3s, FT alto de movimentos off-ball)
    scores["perimetro"] = (
        min(pct_3 * 100, 40) +           # até 40 pts se >40% das tentativas forem de 3
        min(fg3a * 4, 30) +              # volume de tentativas de 3
        (10 if fta < 3 else 0)           # poucas FTs → não penetra muito
    )

    # Finalizador/Atacante (penetração, FT alto, 2s perto)
    scores["atacante"] = (
        min(fta * 5, 35) +               # free throws = penetração
        min(pct_2 * 60, 30) +            # maioria das tentativas de 2
        (15 if ast < 4 else 0)           # não é passador → atacante puro
    )

    # Playmaker/Armador (assistências, baixo usg para o volume de pts)
    scores["playmaker"] = (
        min(ast * 7, 45) +               # volume de assistências
        min((pts / max(usg, 1)) * 30, 25) # eficiência de pontos por uso
    )

    # Interior/Pivô (rebotes, 2s perto do aro, FTs)
    scores["interior"] = (
        min(reb * 5, 35) +
        min(fta * 4, 25) +
        min(pct_2 * 40, 20)
    )

    # Dois-para-um / Versatil (scores equilibrados)
    scores["versatil"] = 100 - max(scores.values()) if max(scores.values()) > 0 else 25

    # Normaliza para 0-100
    total = sum(scores.values()) or 1
    scores_norm = {k: round(v / total * 100) for k, v in scores.items()}

    # Tipo primário e secundário
    sorted_styles = sorted(scores_norm.items(), key=lambda x: x[1], reverse=True)
    tipo_prim = sorted_styles[0][0]
    tipo_sec  = sorted_styles[1][0] if len(sorted_styles) > 1 else None

    ESTILOS_MAP = {
        "perimetro": {"label": "🎯 Atirador de Perímetro", "cor": "#00d4ff",
                      "desc": "Joga off-ball, arremessa muitos 3s, eficiente do arco"},
        "atacante":  {"label": "⚡ Atacante/Finalizador",  "cor": "#ff6b35",
                      "desc": "Penetra, gera faltas, finaliza perto do aro"},
        "playmaker": {"label": "🎮 Playmaker/Armador",     "cor": "#00e676",
                      "desc": "Cria para os outros, visão de jogo, baixo turnover"},
        "interior":  {"label": "💪 Interior/Pivô",         "cor": "#c084fc",
                      "desc": "Domina o garrafão, rebotes, jogo de costas"},
        "versatil":  {"label": "🔀 Versátil/Curinga",      "cor": "#ffd600",
                      "desc": "Equilibrado em múltiplas funções"},
    }

    return {
        "tipo_prim":  tipo_prim,
        "tipo_sec":   tipo_sec,
        "scores":     scores_norm,
        "info_prim":  ESTILOS_MAP.get(tipo_prim, {}),
        "info_sec":   ESTILOS_MAP.get(tipo_sec, {}),
        "pct_3":      round(pct_3 * 100, 1),
        "fta_pg":     round(fta, 1),
        "ast_pg":     round(ast, 1),
        "reb_pg":     round(reb, 1),
    }


@st.cache_data(ttl=3600, show_spinner=False)
def buscar_defesa_adversario(team_id: int, season: str = None) -> dict:
    """Busca estatísticas defensivas do time adversário via nba_api."""
    if season is None:
        season = get_temporada_atual()
    from nba_api.stats.endpoints import leaguedashteamstats
    time.sleep(0.6)
    try:
        base = leaguedashteamstats.LeagueDashTeamStats(
            season=season,
            measure_type_simple="Opponent",
            per_mode_simple="PerGame",
            timeout=30,
        )
        df = base.get_data_frames()[0]
        row = df[df["TEAM_ID"] == team_id]
        if row.empty:
            return {}
        r = row.iloc[0]

        # Ranking defensivo — menor pts concedidos = melhor defesa
        df_sorted = df.sort_values("OPP_PTS", ascending=True).reset_index(drop=True)
        rank_idx  = df_sorted[df_sorted["TEAM_ID"] == team_id].index
        rank_def  = int(rank_idx[0]) + 1 if len(rank_idx) else None
        n_teams   = len(df)

        pts_conc   = round(float(r.get("OPP_PTS", 0)), 1)
        media_liga = round(float(df["OPP_PTS"].mean()), 1)

        if rank_def and rank_def <= 10:
            def_label, def_cor = "🛡️ Defesa FORTE", "#00e676"
        elif rank_def and rank_def <= 20:
            def_label, def_cor = "⚖️ Defesa MÉDIA", "#ffd600"
        else:
            def_label, def_cor = "🔓 Defesa FRACA", "#ff3d57"

        # Forma recente (últimos 5 jogos)
        try:
            from nba_api.stats.endpoints import teamgamelog
            time.sleep(0.4)
            log    = teamgamelog.TeamGameLog(team_id=team_id, season=season, timeout=20)
            df_log = log.get_data_frames()[0].head(5)
            forma  = "".join(["W" if wl == "W" else "L" for wl in df_log["WL"]])
        except Exception:
            forma = "—"

        return {
            "team_id":        team_id,
            "team_name":      str(r.get("TEAM_NAME", "")),
            "pts_concedidos": pts_conc,
            "reb_concedidos": round(float(r.get("OPP_REB", 0)), 1),
            "ast_concedidos": round(float(r.get("OPP_AST", 0)), 1),
            "rank_def_pts":   rank_def,
            "n_teams":        n_teams,
            "media_liga_pts": media_liga,
            "def_label":      def_label,
            "def_cor":        def_cor,
            "forma":          forma,
        }
    except Exception:
        return {}


@st.cache_data(ttl=3600, show_spinner=False)
def buscar_pace_adversario(team_id: int, season: str = None) -> dict:
    """Busca Pace e Off/Def Rating do time adversário."""
    if season is None:
        season = get_temporada_atual()
    from nba_api.stats.endpoints import leaguedashteamstats
    time.sleep(0.6)
    try:
        adv = leaguedashteamstats.LeagueDashTeamStats(
            season=season,
            measure_type_simple="Advanced",
            per_mode_simple="PerGame",
            timeout=30,
        )
        df = adv.get_data_frames()[0]
        row = df[df["TEAM_ID"] == team_id]
        if row.empty:
            return {}
        r = row.iloc[0]

        # Ranking de Pace na liga
        df_sorted = df.sort_values("PACE", ascending=False).reset_index(drop=True)
        rank_pace_idx = df_sorted[df_sorted["TEAM_ID"] == team_id].index
        rank_pace = int(rank_pace_idx[0]) + 1 if len(rank_pace_idx) else None

        pace_val = round(float(r.get("PACE", 0)), 1)
        # Média da liga ~100, acima = jogo rápido, abaixo = lento
        if pace_val >= 102:
            pace_label, pace_cor = "🚀 Ritmo RÁPIDO",   "#ff6b35"
        elif pace_val >= 99:
            pace_label, pace_cor = "⚖️ Ritmo MÉDIO",    "#ffd600"
        else:
            pace_label, pace_cor = "🐢 Ritmo LENTO",    "#00d4ff"

        return {
            "pace":       pace_val,
            "pace_label": pace_label,
            "pace_cor":   pace_cor,
            "rank_pace":  rank_pace,
            "n_teams":    len(df),
            "off_rating": round(float(r.get("OFF_RATING", 0)), 1),
            "def_rating": round(float(r.get("DEF_RATING", 0)), 1),
        }
    except Exception:
        return {}


@st.cache_data(ttl=3600, show_spinner=False)
def buscar_vulnerabilidade_estilo(team_id: int, season: str = None) -> dict:
    """
    Analisa vulnerabilidades defensivas do adversário por tipo de ataque.
    Usa LeagueDashTeamStats (Opponent) para concedidos de 3pts, FT, etc.
    """
    if season is None:
        season = get_temporada_atual()
    from nba_api.stats.endpoints import leaguedashteamstats
    time.sleep(0.6)
    try:
        opp = leaguedashteamstats.LeagueDashTeamStats(
            season=season,
            measure_type_simple="Opponent",
            per_mode_simple="PerGame",
            timeout=30,
        )
        df = opp.get_data_frames()[0]
        if df.empty:
            return {}
        row = df[df["TEAM_ID"] == team_id]
        if row.empty:
            return {}
        r = row.iloc[0]

        # Rankings (1=pior defesa = mais vulnerável)
        def rank_col(col, ascending=False):
            """Rank crescente = mais vulnerável."""
            df_s = df.sort_values(col, ascending=ascending).reset_index(drop=True)
            idx  = df_s[df_s["TEAM_ID"] == team_id].index
            return (int(idx[0]) + 1) if len(idx) else None

        n = len(df)
        fg3a_conc = round(float(r.get("FG3A", 0)), 1)
        fg3_pct   = round(float(r.get("FG3_PCT", 0)) * 100, 1)
        fg2a_conc = round(float(r.get("FGA", 0)) - float(r.get("FG3A", 0)), 1)
        fta_conc  = round(float(r.get("FTA", 0)), 1)
        ast_conc  = round(float(r.get("AST", 0)), 1)

        rank_3   = rank_col("FG3_PCT", ascending=False)   # mais % de 3 concedida = mais vuln
        rank_ft  = rank_col("FTA",     ascending=False)   # mais FTAs concedidas = mais vuln penetração
        rank_ast = rank_col("AST",     ascending=False)   # mais ASTs concedidas = mais vuln playmakers

        def vuln_label(rank, n):
            if rank is None: return "—", "#5a6478"
            pct = rank / n
            if   pct >= 0.80: return "🔴 MUITO VULNERÁVEL", "#ff3d57"
            elif pct >= 0.60: return "🟠 VULNERÁVEL",        "#ff6b35"
            elif pct >= 0.40: return "🟡 MÉDIO",             "#ffd600"
            else:             return "🟢 BEM PROTEGIDO",     "#00e676"

        lbl_3,  cor_3  = vuln_label(rank_3,  n)
        lbl_ft, cor_ft = vuln_label(rank_ft, n)
        lbl_ast,cor_ast= vuln_label(rank_ast, n)

        return {
            "n_teams":      n,
            # Perímetro / 3pts
            "fg3a_conc":    fg3a_conc,
            "fg3_pct_conc": fg3_pct,
            "rank_3":       rank_3,
            "vuln_3":       lbl_3,
            "cor_3":        cor_3,
            # Penetração / FT
            "fta_conc":     fta_conc,
            "rank_ft":      rank_ft,
            "vuln_ft":      lbl_ft,
            "cor_ft":       cor_ft,
            # Playmakers / AST
            "ast_conc":     ast_conc,
            "rank_ast":     rank_ast,
            "vuln_ast":     lbl_ast,
            "cor_ast":      cor_ast,
        }
    except Exception:
        return {}


def buscar_usage_rate(player_id: int, season: str = None) -> dict:
    """Wrapper de compatibilidade — delega para buscar_stats_avancadas."""
    stats = buscar_stats_avancadas(player_id, season)
    return {
        "usg_pct": stats.get("usg_adv") or stats.get("usg_pct"),
        "pace":    stats.get("pace_adv") or stats.get("pace"),
        "pie":     stats.get("pie"),
    }
    """
    Busca estatísticas DEFENSIVAS do adversário via LeagueDashTeamStats.
    Retorna pontos concedidos por jogo, rating defensivo e ranking.
    """
    if season is None:
        season = get_temporada_atual()
    from nba_api.stats.endpoints import leaguedashteamstats, teamgamelog
    time.sleep(0.8)

    resultado = {}

    # ── Ranking defensivo da liga (pontos concedidos) ──────
    try:
        lg = leaguedashteamstats.LeagueDashTeamStats(
            season=season,
            measure_type_simple="Opponent",
            per_mode_simple="PerGame",
            timeout=30,
        )
        df_lg = lg.get_data_frames()[0]
        if not df_lg.empty and team_id:
            row = df_lg[df_lg["TEAM_ID"] == team_id]
            if not row.empty:
                r = row.iloc[0]
                # Ranking: posição no df ordenado por PTS_opp (crescente = melhor defesa)
                df_sorted = df_lg.sort_values("PTS", ascending=True).reset_index(drop=True)
                rank_idx = df_sorted[df_sorted["TEAM_ID"] == team_id].index
                rank = int(rank_idx[0]) + 1 if len(rank_idx) else None
                n_teams = len(df_lg)

                resultado["pts_concedidos"]   = round(float(r.get("PTS", 0)), 1)
                resultado["reb_concedidos"]   = round(float(r.get("REB", 0)), 1)
                resultado["ast_concedidos"]   = round(float(r.get("AST", 0)), 1)
                resultado["rank_def_pts"]     = rank
                resultado["n_teams"]          = n_teams
                resultado["team_name"]        = str(r.get("TEAM_NAME", ""))
                # Rating da defesa (menor = melhor)
                resultado["def_rating_rank"]  = rank
                # Classifica a defesa
                if rank and n_teams:
                    pct = rank / n_teams
                    if pct <= 0.10:
                        resultado["def_label"] = "🔒 Defesa ELITE"
                        resultado["def_cor"]   = "#ff3d57"
                    elif pct <= 0.30:
                        resultado["def_label"] = "💪 Defesa FORTE"
                        resultado["def_cor"]   = "#ff6b35"
                    elif pct <= 0.60:
                        resultado["def_label"] = "⚖️ Defesa MÉDIA"
                        resultado["def_cor"]   = "#ffd600"
                    else:
                        resultado["def_label"] = "✅ Defesa FRACA"
                        resultado["def_cor"]   = "#00e676"
    except Exception:
        pass

    # ── Últimos 10 jogos do time (para forma recente) ──────
    try:
        time.sleep(0.5)
        tlog = teamgamelog.TeamGameLog(team_id=team_id, season=season, timeout=30)
        df_t = tlog.get_data_frames()[0]
        if not df_t.empty:
            ul10 = df_t.head(10)
            vit = len(ul10[ul10["WL"] == "W"]) if "WL" in ul10.columns else 0
            resultado["jogos_recentes"] = len(ul10)
            resultado["vitorias"]       = vit
            resultado["derrotas"]       = len(ul10) - vit
            resultado["forma"]          = "🔥 Boa forma" if vit >= 7 else ("⚠️ Má forma" if vit <= 3 else "⚖️ Regular")
    except Exception:
        pass

    return resultado


@st.cache_data(ttl=3600, show_spinner=False)
def buscar_historico_vs_adversario(player_id: int, abrev_adv: str, temporadas: list) -> dict:
    """
    Extrai do game log do jogador os jogos contra o adversário específico
    e calcula médias para PTS, REB e AST.
    """
    df_all = buscar_todas_temporadas(player_id, temporadas)
    if df_all.empty:
        return {}
    mask = df_all["MATCHUP"].str.contains(abrev_adv, case=False, na=False)
    sub  = df_all[mask]
    if sub.empty:
        return {"jogos": 0}
    result = {"jogos": len(sub)}
    for col, key in [("PTS", "pts"), ("REB", "reb"), ("AST", "ast")]:
        if col in sub.columns:
            result[key] = round(sub[col].mean(), 1)
    return result


def encontrar_id_time(abreviacao: str):
    from nba_api.stats.static import teams
    for t in teams.get_teams():
        if t["abbreviation"].upper() == abreviacao.upper():
            return t["id"]
    return None


# ══════════════════════════════════════════════════════════════
# ANÁLISE OVER/UNDER
# ══════════════════════════════════════════════════════════════

STAT_COLS = {
    "Pontos (PTS)":               "PTS",
    "Rebotes Totais (REB)":       "REB",
    "Rebotes Ofensivos (OREB)":   "OREB",
    "Rebotes Defensivos (DREB)":  "DREB",
    "Assistências (AST)":         "AST",
    "Tocos (BLK)":                "BLK",
    "Roubadas (STL)":             "STL",
    "Fantasy Points":             "FANTASY_PTS",
}


def calcular_ou(df: pd.DataFrame, col: str, linha: float) -> dict:
    result = {}
    total = len(df)
    result["total"]     = total
    result["media"]     = round(df[col].mean(), 1)
    result["media_l10"] = round(df[col].tail(10).mean(), 1)
    result["media_l5"]  = round(df[col].tail(5).mean(), 1)
    result["max"]       = round(df[col].max(), 1)
    result["min"]       = round(df[col].min(), 1)
    result["std"]       = round(df[col].std(), 1)

    over = len(df[df[col] > linha])
    result["prob_over"]  = round((over / total) * 100, 1) if total else 0
    result["prob_under"] = round(100 - result["prob_over"], 1)

    # Por temporada
    result["por_temporada"] = {}
    for temp in df["SEASON"].unique():
        sub = df[df["SEASON"] == temp]
        n = len(sub)
        ov = len(sub[sub[col] > linha])
        result["por_temporada"][temp] = {
            "jogos": n,
            "media": round(sub[col].mean(), 1),
            "over":  round((ov / n) * 100, 1) if n else 0,
        }

    # ── Splits contextuais ─────────────────────────────────
    # Home vs Away
    for loc, flag in [("home", 1), ("away", 0)]:
        sub = df[df["HOME"] == flag]
        if len(sub) >= 3:
            ov = len(sub[sub[col] > linha])
            result[f"media_{loc}"]    = round(sub[col].mean(), 1)
            result[f"over_{loc}"]     = round((ov / len(sub)) * 100, 1)
            result[f"jogos_{loc}"]    = len(sub)
        else:
            result[f"media_{loc}"] = result[f"over_{loc}"] = result[f"jogos_{loc}"] = "—"

    # Com descanso (REST_DAYS >= 2) vs Back-to-back
    for ctx, mask in [("rest", df["REST_DAYS"] >= 2), ("b2b", df["B2B"] == 1)]:
        sub = df[mask]
        if len(sub) >= 3:
            ov = len(sub[sub[col] > linha])
            result[f"media_{ctx}"] = round(sub[col].mean(), 1)
            result[f"over_{ctx}"]  = round((ov / len(sub)) * 100, 1)
            result[f"jogos_{ctx}"] = len(sub)
        else:
            result[f"media_{ctx}"] = result[f"over_{ctx}"] = result[f"jogos_{ctx}"] = "—"

    return result


def analisar_adversario(df: pd.DataFrame, col: str, linha: float, adv: str) -> dict:
    mask = df["MATCHUP"].str.contains(adv, case=False, na=False)
    sub = df[mask].copy()
    if sub.empty:
        return {"encontrado": False}

    result = {"encontrado": True, "jogos": len(sub)}
    result["media"]      = round(sub[col].mean(), 1)
    over = len(sub[sub[col] > linha])
    result["prob_over"]  = round((over / len(sub)) * 100, 1)
    result["prob_under"] = round(100 - result["prob_over"], 1)

    result["por_temporada"] = {}
    for temp in sub["SEASON"].unique():
        st2 = sub[sub["SEASON"] == temp]
        result["por_temporada"][temp] = {
            "jogos": len(st2),
            "media": round(st2[col].mean(), 1),
        }

    ultimos = sub.sort_values("GAME_DATE", ascending=False).head(5)
    result["ultimos"] = ultimos[["GAME_DATE", "SEASON", "MATCHUP", "WL", col]].copy()
    return result


def gerar_veredito(prob_over: float, col: str, linha: float) -> dict:
    if prob_over >= 68:
        return {"cls": "over-forte",  "icon": "✅", "texto": f"OVER MUITO FORTE — {prob_over:.0f}% de frequência"}
    elif prob_over >= 55:
        return {"cls": "over-forte",  "icon": "✅", "texto": f"OVER CONSISTENTE — {prob_over:.0f}% de frequência"}
    elif prob_over <= 25:
        return {"cls": "under-forte", "icon": "⛔", "texto": f"UNDER MUITO FORTE — {100-prob_over:.0f}% de frequência"}
    elif prob_over <= 38:
        return {"cls": "under-forte", "icon": "⛔", "texto": f"UNDER CONSISTENTE — {100-prob_over:.0f}% de frequência"}
    else:
        return {"cls": "equilibrado", "icon": "⚠️", "texto": "RISCO ALTO — frequência equilibrada"}


# ══════════════════════════════════════════════════════════════
# ALERTA DE TENDÊNCIA / STREAK
# ══════════════════════════════════════════════════════════════

def calcular_alertas_tendencia(df: pd.DataFrame, col: str, linha: float) -> list:
    """
    Detecta padrões e retorna lista de alertas com: tipo, título, descrição.
    Tipos: hot, cold, rise, fall, info
    """
    alertas = []
    serie   = df[col].dropna()
    if len(serie) < 5:
        return alertas

    # ── 1. Streak ativa de OVER / UNDER ──────────────────────
    streak_over  = 0
    streak_under = 0
    for v in reversed(serie.values):
        if v > linha:
            if streak_under > 0: break
            streak_over += 1
        else:
            if streak_over > 0: break
            streak_under += 1

    if streak_over >= 3:
        alertas.append({
            "tipo":  "hot",
            "icon":  "🔥",
            "title": f"STREAK OVER — {streak_over} jogos consecutivos",
            "desc":  f"Bateu a linha de {linha} nos últimos {streak_over} jogos.",
        })
    elif streak_under >= 3:
        alertas.append({
            "tipo":  "cold",
            "icon":  "🧊",
            "title": f"STREAK UNDER — {streak_under} jogos consecutivos",
            "desc":  f"Ficou abaixo de {linha} nos últimos {streak_under} jogos.",
        })

    # ── 2. Tendência de alta / queda (regressão linear L10) ──
    ultimos10 = serie.tail(10).values
    if len(ultimos10) >= 5:
        x    = np.arange(len(ultimos10))
        coef = np.polyfit(x, ultimos10, 1)[0]   # inclinação
        if coef >= 1.5:
            alertas.append({
                "tipo":  "rise",
                "icon":  "📈",
                "title": f"TENDÊNCIA DE ALTA — +{coef:.1f} pts/jogo",
                "desc":  f"Média crescente nos últimos {len(ultimos10)} jogos.",
            })
        elif coef <= -1.5:
            alertas.append({
                "tipo":  "fall",
                "icon":  "📉",
                "title": f"TENDÊNCIA DE QUEDA — {coef:.1f} pts/jogo",
                "desc":  f"Média decrescente nos últimos {len(ultimos10)} jogos.",
            })

    # ── 3. Alerta de máximo recente ──────────────────────────
    max_temp  = serie.max()
    max_rec5  = serie.tail(5).max()
    media_temp = serie.mean()
    if max_rec5 >= max_temp * 0.95 and max_rec5 > media_temp * 1.4:
        alertas.append({
            "tipo":  "info",
            "icon":  "⭐",
            "title": f"JOGO MONSTRUOSO RECENTE — {max_rec5:.0f} pts",
            "desc":  f"Uma das maiores performances da temporada nos últimos 5 jogos.",
        })

    # ── 4. Média L5 vs média geral ────────────────────────────
    media_l5  = serie.tail(5).mean()
    diff_pct  = (media_l5 - media_temp) / max(media_temp, 1) * 100
    if diff_pct >= 15:
        alertas.append({
            "tipo":  "hot",
            "icon":  "💪",
            "title": f"FORMA QUENTE — L5 {media_l5:.1f} vs média {media_temp:.1f}",
            "desc":  f"Últimos 5 jogos {diff_pct:.0f}% acima da média da temporada.",
        })
    elif diff_pct <= -15:
        alertas.append({
            "tipo":  "cold",
            "icon":  "😰",
            "title": f"FORMA FRIA — L5 {media_l5:.1f} vs média {media_temp:.1f}",
            "desc":  f"Últimos 5 jogos {abs(diff_pct):.0f}% abaixo da média da temporada.",
        })

    # ── 5. B2B alert ─────────────────────────────────────────
    if "B2B" in df.columns and "REST_DAYS" in df.columns:
        m_b2b  = df[df["B2B"] == 1][col].mean()  if len(df[df["B2B"] == 1]) >= 4 else None
        m_rest = df[df["REST_DAYS"] >= 2][col].mean() if len(df[df["REST_DAYS"] >= 2]) >= 4 else None
        if m_b2b is not None and m_rest is not None:
            diff = m_rest - m_b2b
            if diff >= 3:
                alertas.append({
                    "tipo":  "info",
                    "icon":  "😴",
                    "title": f"MELHOR DESCANSADO — +{diff:.1f} a mais c/ descanso",
                    "desc":  f"Descansado: {m_rest:.1f} | B2B: {m_b2b:.1f} — impacto significativo.",
                })

    return alertas


def render_alertas_tendencia(alertas: list, nome: str):
    if not alertas:
        return
    st.markdown(
        '<div class="sec-title"><span class="dot"></span> ALERTAS DE TENDÊNCIA</div>',
        unsafe_allow_html=True,
    )
    html = '<div class="alert-strip">'
    for a in alertas:
        html += (
            '<div class="alert-box ' + a["tipo"] + '">'
            + '<div class="al-icon">' + a["icon"] + '</div>'
            + '<div>'
            + '<div class="al-title">' + a["title"] + '</div>'
            + '<div class="al-desc">' + a["desc"] + '</div>'
            + '</div>'
            + '</div>'
        )
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# SIMULAÇÃO MONTE CARLO
# ══════════════════════════════════════════════════════════════

def simular_monte_carlo(
    df: pd.DataFrame,
    col: str,
    linha: float,
    n_sim: int = 10_000,
) -> dict:
    """
    Simula n_sim jogos usando distribuição normal ajustada ao histórico.
    Retorna resultados e percentis para visualização.
    """
    serie  = df[col].dropna().values.astype(float)
    media  = serie.mean()
    std    = serie.std()
    # usa distribuição ligeiramente assimétrica (skew) se disponível
    try:
        from scipy.stats import skewnorm
        from scipy.stats import skew as calc_skew
        sk = calc_skew(serie)
        sims = skewnorm.rvs(a=sk, loc=media, scale=std, size=n_sim, random_state=42)
    except ImportError:
        rng  = np.random.default_rng(42)
        sims = rng.normal(loc=media, scale=std, size=n_sim)

    sims = np.clip(sims, 0, None)
    prob_over = float((sims > linha).mean() * 100)

    percentis = {
        "p10": round(float(np.percentile(sims, 10)), 1),
        "p25": round(float(np.percentile(sims, 25)), 1),
        "p50": round(float(np.percentile(sims, 50)), 1),
        "p75": round(float(np.percentile(sims, 75)), 1),
        "p90": round(float(np.percentile(sims, 90)), 1),
    }
    return {
        "sims":       sims,
        "prob_over":  round(prob_over, 1),
        "prob_under": round(100 - prob_over, 1),
        "media":      round(media, 1),
        "std":        round(std, 1),
        "percentis":  percentis,
        "n_sim":      n_sim,
    }


def grafico_monte_carlo(mc: dict, col: str, linha: float, label: str) -> go.Figure:
    sims   = mc["sims"]
    counts, bins = np.histogram(sims, bins=60)
    bin_centers  = (bins[:-1] + bins[1:]) / 2

    cor_over  = np.array(["rgba(0,230,118,0.65)" if b > linha else "rgba(255,61,87,0.55)"
                           for b in bin_centers])

    fig = go.Figure()

    # Barras coloridas por over/under
    fig.add_trace(go.Bar(
        x=bin_centers, y=counts,
        marker_color=cor_over,
        marker_line_width=0,
        name="Simulações",
        hovertemplate=label + ": <b>%{x:.1f}</b><br>Freq: %{y}<extra></extra>",
    ))

    # Linha da linha O/U
    fig.add_vline(
        x=linha, line_dash="dash", line_color="#ff6b35", line_width=2,
        annotation_text="Linha " + str(linha),
        annotation_font_color="#ff6b35", annotation_font_size=11,
        annotation_position="top right",
    )
    # Mediana
    fig.add_vline(
        x=mc["percentis"]["p50"], line_dash="dot",
        line_color="rgba(0,212,255,.7)", line_width=1.5,
        annotation_text="Mediana " + str(mc["percentis"]["p50"]),
        annotation_font_color="rgba(0,212,255,.8)", annotation_font_size=10,
    )
    # Faixa P25-P75
    fig.add_vrect(
        x0=mc["percentis"]["p25"], x1=mc["percentis"]["p75"],
        fillcolor="rgba(255,214,0,0.06)", line_width=0,
        annotation_text="50% central", annotation_position="top left",
        annotation_font_color="#ffd600", annotation_font_size=9,
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=30, b=20, l=0, r=0),
        height=320,
        bargap=0.02,
        xaxis=dict(showgrid=False, title=label, title_font_color="#5a6478",
                   tickfont=dict(size=10)),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)",
                   title="Frequência", title_font_color="#5a6478"),
        showlegend=False,
    )
    return fig


def render_monte_carlo(mc: dict, stat_label: str, linha: float):
    label_clean = stat_label.split(" (")[0]
    p = mc["percentis"]
    prob_cor  = "#00e676" if mc["prob_over"] >= 55 else ("#ff3d57" if mc["prob_over"] <= 45 else "#ffd600")

    resumo_html = '<div class="mc-summary">'
    items = [
        (str(mc["prob_over"]) + "%",   "PROB. OVER"),
        (str(mc["prob_under"]) + "%",  "PROB. UNDER"),
        (str(p["p10"]),                "P10"),
        (str(p["p25"]),                "P25"),
        (str(p["p50"]),                "MEDIANA"),
        (str(p["p75"]),                "P75"),
        (str(p["p90"]),                "P90"),
        (str(mc["n_sim"] // 1000) + "k", "SIMULAÇÕES"),
    ]
    for val, lbl in items:
        cor = prob_cor if lbl in ("PROB. OVER", "PROB. UNDER") else "var(--text)"
        resumo_html += (
            '<div class="mc-stat">'
            + '<div class="mc-val" style="color:' + cor + '">' + val + '</div>'
            + '<div class="mc-label">' + lbl + '</div>'
            + '</div>'
        )
    resumo_html += '</div>'

    st.markdown(
        '<div class="sec-title"><span class="dot"></span>'
        ' SIMULAÇÃO MONTE CARLO — ' + str(mc["n_sim"] // 1000) + 'k ITERAÇÕES</div>',
        unsafe_allow_html=True,
    )
    st.markdown(resumo_html, unsafe_allow_html=True)
    fig = grafico_monte_carlo(mc, "col", linha, label_clean)
    st.plotly_chart(fig, width='stretch', config={"displayModeBar": False})
    st.caption(
        f"Distribuição baseada em {mc['media']} ± {mc['std']} (média ± desvio padrão histórico). "
        "Verde = acima da linha | Vermelho = abaixo. Faixa amarela = intervalo P25–P75."
    )


# ══════════════════════════════════════════════════════════════
# COMPARAÇÃO ENTRE JOGADORES
# ══════════════════════════════════════════════════════════════

def render_comparacao(
    df1: pd.DataFrame, df2: pd.DataFrame,
    nome1: str, nome2: str,
    stat_col: str, linha: float,
):
    """Renderiza comparação lado a lado entre dois jogadores."""
    if df1.empty or df2.empty:
        st.warning("Sem dados suficientes para comparar os jogadores selecionados.")
        return

    label_clean = stat_col

    # ── Tabela comparativa de médias ─────────────────────────
    stats_comp = ["PTS", "REB", "AST", "BLK", "STL", "FG_PCT", "TS_PCT", "FANTASY_PTS"]
    labels_map = {
        "PTS": "Pontos", "REB": "Rebotes", "AST": "Assistências",
        "BLK": "Tocos", "STL": "Roubadas", "FG_PCT": "FG%",
        "TS_PCT": "TS%", "FANTASY_PTS": "Fantasy Pts",
    }

    rows = []
    for sc in stats_comp:
        if sc not in df1.columns or sc not in df2.columns:
            continue
        v1 = round(df1[sc].mean(), 1)
        v2 = round(df2[sc].mean(), 1)
        pct = sc in ("FG_PCT", "TS_PCT")
        rows.append({
            "stat": sc,
            "label": labels_map.get(sc, sc),
            "v1": round(v1 * 100, 1) if pct else v1,
            "v2": round(v2 * 100, 1) if pct else v2,
            "pct": pct,
        })

    # Header
    header_html = (
        '<div class="cmp-header">'
        + '<div class="cmp-player"><div class="cp-name" style="color:var(--accent)">'
        + nome1 + '</div>'
        + '<div class="cp-info">' + str(len(df1)) + ' jogos analisados</div></div>'
        + '<div class="cmp-vs">VS</div>'
        + '<div class="cmp-player" style="text-align:right">'
        + '<div class="cp-name" style="color:var(--accent2)">' + nome2 + '</div>'
        + '<div class="cp-info">' + str(len(df2)) + ' jogos analisados</div></div>'
        + '</div>'
    )
    st.markdown(header_html, unsafe_allow_html=True)

    col_table, col_chart = st.columns([1, 2])

    with col_table:
        # Tabela de linhas comparativas
        rows_html = ""
        for r in rows:
            v1, v2 = r["v1"], r["v2"]
            total  = max(v1 + v2, 0.01)
            w1     = round(v1 / total * 100)
            w2     = 100 - w1
            suf    = "%" if r["pct"] else ""
            c1     = "var(--accent)"  if v1 >= v2 else "var(--muted)"
            c2     = "var(--accent2)" if v2 >  v1 else "var(--muted)"
            rows_html += (
                '<div class="cmp-stat-row">'
                + '<div class="cr-label">' + r["label"] + '</div>'
                + '<div class="cr-v1" style="color:' + c1 + '">' + str(v1) + suf + '</div>'
                + '<div class="cr-bar">'
                + '<div class="bar-seg1" style="width:' + str(w1) + '%"></div>'
                + '<div class="bar-seg2" style="width:' + str(w2) + '%"></div>'
                + '</div>'
                + '<div class="cr-v2" style="color:' + c2 + '">' + str(v2) + suf + '</div>'
                + '</div>'
            )
        st.markdown(
            '<div style="background:var(--bg2);border:1px solid var(--border);'
            'border-radius:12px;padding:1rem 1.2rem;">' + rows_html + '</div>',
            unsafe_allow_html=True,
        )

    with col_chart:
        # Gráfico de barras agrupadas
        stats_bar = [r for r in rows if r["stat"] in ("PTS", "REB", "AST")]
        cats  = [r["label"] for r in stats_bar]
        vals1 = [r["v1"] for r in stats_bar]
        vals2 = [r["v2"] for r in stats_bar]

        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            name=nome1, x=cats, y=vals1,
            marker_color="rgba(0,212,255,.7)",
            text=[str(v) for v in vals1], textposition="outside",
            textfont=dict(size=11, color="#e8edf5"),
        ))
        fig_bar.add_trace(go.Bar(
            name=nome2, x=cats, y=vals2,
            marker_color="rgba(255,107,53,.7)",
            text=[str(v) for v in vals2], textposition="outside",
            textfont=dict(size=11, color="#e8edf5"),
        ))
        fig_bar.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=10, b=10, l=0, r=0),
            height=260, barmode="group", bargap=0.2, bargroupgap=0.08,
            legend=dict(orientation="h", y=1.05, x=0,
                        bgcolor="rgba(0,0,0,0)", font=dict(size=10, color="#9aa3b2")),
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)"),
        )
        st.plotly_chart(fig_bar, width='stretch', config={"displayModeBar": False})

    # Gráfico de linha temporal
    st.markdown(
        '<div class="sec-title"><span class="dot"></span> EVOLUÇÃO — '
        + stat_col + ' (ÚLTIMOS 20 JOGOS)</div>',
        unsafe_allow_html=True,
    )
    if stat_col in df1.columns and stat_col in df2.columns:
        d1_plot = df1.sort_values("GAME_DATE").tail(20).copy()
        d2_plot = df2.sort_values("GAME_DATE").tail(20).copy()

        fig_ln = go.Figure()
        fig_ln.add_hline(y=linha, line_dash="dash", line_color="#ff6b35", line_width=1.5,
                         annotation_text="Linha " + str(linha),
                         annotation_font_color="#ff6b35", annotation_font_size=10)
        for df_p, nome_p, cor in [(d1_plot, nome1, "#00d4ff"), (d2_plot, nome2, "#ff6b35")]:
            fig_ln.add_trace(go.Scatter(
                x=list(range(1, len(df_p) + 1)), y=df_p[stat_col],
                mode="lines+markers", name=nome_p,
                line=dict(color=cor, width=2),
                marker=dict(size=7, color=cor, line=dict(color="#080b10", width=1)),
                hovertemplate="Jogo %{x}<br>" + nome_p + ": <b>%{y}</b><extra></extra>",
            ))
        fig_ln.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=10, b=10, l=0, r=0), height=280,
            xaxis=dict(showgrid=False, title="Últimos jogos (1 = mais antigo)"),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)"),
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)",
                        font=dict(size=10, color="#9aa3b2")),
            hovermode="x unified",
        )
        st.plotly_chart(fig_ln, width='stretch', config={"displayModeBar": False})

    # Over/Under comparativo
    st.markdown(
        '<div class="sec-title"><span class="dot"></span> OVER/UNDER '
        + str(linha) + ' — COMPARATIVO</div>',
        unsafe_allow_html=True,
    )
    if stat_col in df1.columns and stat_col in df2.columns:
        def _ou_stats(df, col, ln):
            total = len(df)
            over  = int((df[col] > ln).sum())
            return {
                "pct_over": round(over / total * 100, 1) if total else 0,
                "media":    round(df[col].mean(), 1),
                "l5":       round(df[col].tail(5).mean(), 1),
            }
        ou1 = _ou_stats(df1, stat_col, linha)
        ou2 = _ou_stats(df2, stat_col, linha)
        ou_cols = st.columns(2)
        for col_c, nome_p, ou, cor in [
            (ou_cols[0], nome1, ou1, "#00d4ff"),
            (ou_cols[1], nome2, ou2, "#ff6b35"),
        ]:
            with col_c:
                st.markdown(
                    '<div style="background:var(--bg2);border:1px solid var(--border);'
                    'border-radius:12px;padding:1rem 1.2rem;">'
                    '<div style="font-family:Oswald,sans-serif;font-size:.9rem;font-weight:600;'
                    'color:' + cor + ';letter-spacing:1px;margin-bottom:.7rem;">' + nome_p + '</div>'
                    '<div class="cmp-stat-row"><div class="cr-label">Média</div>'
                    '<div style="font-weight:700">' + str(ou["media"]) + '</div></div>'
                    '<div class="cmp-stat-row"><div class="cr-label">Média L5</div>'
                    '<div style="font-weight:700">' + str(ou["l5"]) + '</div></div>'
                    '<div class="cmp-stat-row"><div class="cr-label">OVER ' + str(linha) + '</div>'
                    '<div style="font-weight:700;color:#00e676">' + str(ou["pct_over"]) + '%</div></div>'
                    '<div class="cmp-stat-row"><div class="cr-label">UNDER ' + str(linha) + '</div>'
                    '<div style="font-weight:700;color:#ff3d57">'
                    + str(round(100 - ou["pct_over"], 1)) + '%</div></div>'
                    '</div>',
                    unsafe_allow_html=True,
                )

# Mapa de nomes de apostas para stat_col
STAT_TO_MARKET = {
    "PTS":  ["player_points", "player_points_alternate"],
    "REB":  ["player_rebounds", "player_rebounds_alternate"],
    "AST":  ["player_assists", "player_assists_alternate"],
    "BLK":  ["player_blocks"],
    "STL":  ["player_steals"],
    "OREB": ["player_offensive_rebounds"],
    "DREB": ["player_defensive_rebounds"],
    "FANTASY_PTS": ["player_double_double"],
}

# Casas de apostas suportadas (The Odds API)
BOOKMAKERS_PREF = [
    "draftkings", "fanduel", "betmgm", "caesars",
    "pointsbet", "betrivers", "unibet", "bovada",
    "bet365", "pinnacle",
]


@st.cache_data(ttl=300, show_spinner=False)
def buscar_jogos_nba(api_key: str) -> list:
    """Busca jogos NBA do dia via The Odds API."""
    url = "https://api.the-odds-api.com/v4/sports/basketball_nba/events"
    try:
        r = requests.get(url, params={"apiKey": api_key}, timeout=10)
        if r.status_code == 401:
            return {"erro": "API Key inválida. Verifique sua chave em the-odds-api.com"}
        if r.status_code == 422:
            return {"erro": "Sem jogos NBA disponíveis no momento."}
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"erro": "Sem conexão com The Odds API."}
    except Exception as e:
        return {"erro": str(e)}


@st.cache_data(ttl=300, show_spinner=False)
def buscar_odds_player_props(api_key: str, event_id: str, markets: list) -> dict:
    """Busca player props de um evento específico."""
    url = f"https://api.the-odds-api.com/v4/sports/basketball_nba/events/{event_id}/odds"
    markets_str = ",".join(markets)
    try:
        r = requests.get(url, params={
            "apiKey":     api_key,
            "regions":    "us",
            "markets":    markets_str,
            "oddsFormat": "american",
        }, timeout=12)
        if r.status_code in (401, 422):
            return {}
        r.raise_for_status()
        return r.json()
    except Exception:
        return {}


def americana_para_impliedprob(odd: int) -> float:
    if odd > 0:
        return 100 / (odd + 100)
    else:
        return abs(odd) / (abs(odd) + 100)


def americana_para_decimal(odd: int) -> float:
    if odd > 0:
        return round(odd / 100 + 1, 3)
    else:
        return round(100 / abs(odd) + 1, 3)


def calcular_ev(prob_historica: float, odd_americana: int) -> float:
    """EV% = prob_nossa × (decimal−1) − (1−prob_nossa) × 100"""
    prob    = prob_historica / 100
    decimal = americana_para_decimal(odd_americana)
    ev      = prob * (decimal - 1) - (1 - prob)
    return round(ev * 100, 1)


def gerar_odds_demo(
    df: pd.DataFrame,
    col: str,
    linha: float,
    seed: int = 42,
) -> dict:
    """
    Gera odds simuladas realistas com base no histórico do jogador.
    Usa a prob. histórica de OVER para calibrar as odds de cada casa,
    acrescentando vig e variação aleatória entre bookmakers.

    Retorna o mesmo formato de buscar_props_para_jogo() para que
    render_odds_card() funcione identicamente no modo demo.
    """
    rng   = np.random.default_rng(seed)
    serie = df[col].dropna()
    if serie.empty:
        return {"erro": "Sem dados para gerar odds demo."}

    total    = len(serie)
    n_over   = int((serie > linha).sum())
    prob_true = n_over / total if total else 0.5

    # Casas simuladas com ligeira variação de linha e vig
    CASAS = [
        ("DraftKings",  0.048),
        ("FanDuel",     0.050),
        ("BetMGM",      0.052),
        ("Caesars",     0.055),
        ("PointsBet",   0.058),
        ("BetRivers",   0.054),
        ("Bovada",      0.060),
        ("Bet365",      0.046),
    ]

    bookmakers = []
    todas_over  = []
    todas_under = []

    for nome_bk, vig in CASAS:
        # Varia levemente a linha entre casas (±0.5)
        variacao_linha = rng.choice([-0.5, 0.0, 0.5])
        linha_bk = round(linha + variacao_linha, 1)

        # Recalcula prob com a linha ajustada
        n_over_bk = int((serie > linha_bk).sum())
        prob_bk   = n_over_bk / total if total else 0.5

        # Aplica vig: divide a probabilidade pelo (1 + vig)
        prob_over_vig  = (prob_bk * (1 + vig / 2))
        prob_under_vig = ((1 - prob_bk) * (1 + vig / 2))
        prob_over_vig  = min(prob_over_vig, 0.97)
        prob_under_vig = min(prob_under_vig, 0.97)

        # Converte para odds americanas
        def prob_to_americana(p):
            p = max(0.01, min(0.99, p))
            if p >= 0.5:
                odd = -round((p / (1 - p)) * 100)
            else:
                odd = round(((1 - p) / p) * 100)
            # Arredonda para múltiplos de 5
            return int(round(odd / 5) * 5)

        odd_over  = prob_to_americana(prob_over_vig)
        odd_under = prob_to_americana(prob_under_vig)

        # Pequena variação aleatória ±5
        odd_over  += int(rng.choice([-10, -5, 0, 5, 10]))
        odd_under += int(rng.choice([-10, -5, 0, 5, 10]))

        bookmakers.append({
            "bookmaker": nome_bk,
            "bk_key":    nome_bk.lower().replace(" ", ""),
            "linha":     linha_bk,
            "over":      odd_over,
            "under":     odd_under,
        })
        todas_over.append((odd_over, nome_bk, linha_bk))
        todas_under.append((odd_under, nome_bk, linha_bk))

    melhor_over  = max(todas_over,  key=lambda x: x[0])
    melhor_under = max(todas_under, key=lambda x: x[0])
    linhas_bk    = [b["linha"] for b in bookmakers]
    linha_merc   = round(float(np.median(linhas_bk)), 1)

    return {
        "encontrado":    True,
        "demo":          True,
        "bookmakers":    bookmakers,
        "melhor_over":   melhor_over,
        "melhor_under":  melhor_under,
        "linha_mercado": linha_merc,
        "n_books":       len(bookmakers),
    }


def buscar_props_para_jogo(
    api_key: str, event_id: str, nome_jogador: str, stat_col: str
) -> dict:
    """Busca e processa props de um jogo específico."""
    markets = STAT_TO_MARKET.get(stat_col, ["player_points"])
    data    = buscar_odds_player_props(api_key, event_id, markets)
    if not data:
        return {"erro": f"Sem props de '{nome_jogador}' para {stat_col} neste jogo."}

    bookmakers_result = []
    todas_over  = []
    todas_under = []

    for bk in data.get("bookmakers", []):
        bk_key  = bk.get("key", "")
        bk_nome = bk.get("title", bk_key)
        for mkt in bk.get("markets", []):
            for outcome in mkt.get("outcomes", []):
                desc = outcome.get("description", "").lower()
                if nome_jogador.split()[-1].lower() not in desc:
                    continue
                name = outcome.get("name", "").lower()
                pt   = outcome.get("point")
                pr   = outcome.get("price")
                if pt is None or pr is None:
                    continue
                bk_entry = next((b for b in bookmakers_result if b["bookmaker"] == bk_nome), None)
                if bk_entry is None:
                    bk_entry = {"bookmaker": bk_nome, "bk_key": bk_key,
                                "linha": pt, "over": None, "under": None}
                    bookmakers_result.append(bk_entry)
                if name == "over":
                    bk_entry["over"]  = int(pr)
                    bk_entry["linha"] = pt
                    todas_over.append((int(pr), bk_nome, pt))
                else:
                    bk_entry["under"] = int(pr)
                    todas_under.append((int(pr), bk_nome, pt))

    if not bookmakers_result:
        return {"erro": f"Sem props de '{nome_jogador}' para {stat_col} neste jogo."}

    melhor_over  = max(todas_over,  key=lambda x: x[0]) if todas_over  else None
    melhor_under = max(todas_under, key=lambda x: x[0]) if todas_under else None
    linhas = [b["linha"] for b in bookmakers_result if b["linha"] is not None]
    linha_mercado = round(float(np.median(linhas)), 1) if linhas else None

    return {
        "encontrado":    True,
        "demo":          False,
        "bookmakers":    bookmakers_result,
        "melhor_over":   melhor_over,
        "melhor_under":  melhor_under,
        "linha_mercado": linha_mercado,
        "n_books":       len(bookmakers_result),
    }


def render_odds_card(
    props: dict,
    nome: str,
    stat_label: str,
    linha_usuario: float,
    prob_historica: float,
):
    """Renderiza card de odds (real ou demo) com EV e Vig."""
    label_clean = stat_label.split(" (")[0]

    if "erro" in props:
        st.markdown(
            '<div class="odds-no-key">⚠️ ' + props["erro"] + '</div>',
            unsafe_allow_html=True,
        )
        return

    if not props.get("encontrado"):
        return

    is_demo      = props.get("demo", False)
    bookmakers   = props["bookmakers"]
    melhor_over  = props["melhor_over"]
    melhor_under = props["melhor_under"]
    linha_merc   = props["linha_mercado"]
    n_books      = props["n_books"]

    # Badge: AO VIVO ou SIMULADO
    if is_demo:
        badge_html = (
            '<div class="odds-live-badge" style="background:rgba(255,214,0,.1);'
            'border-color:rgba(255,214,0,.3);color:var(--yellow);">'
            '⚡ MODO DEMO</div>'
        )
    else:
        badge_html = '<div class="odds-live-badge">AO VIVO</div>'

    # Diferença de linha
    diff_txt = ""
    if linha_merc and linha_usuario != linha_merc:
        diff  = round(linha_merc - linha_usuario, 1)
        sinal = "+" if diff > 0 else ""
        diff_txt = (
            ' &nbsp;·&nbsp; <span style="color:var(--yellow)">Sua linha: '
            + str(linha_usuario) + " | Mercado: " + str(linha_merc)
            + " (" + sinal + str(diff) + ")</span>"
        )

    demo_notice = ""
    if is_demo:
        demo_notice = (
            '<div style="font-size:.72rem;background:rgba(255,214,0,.07);'
            'border:1px solid rgba(255,214,0,.2);border-radius:8px;'
            'padding:.5rem .8rem;margin-bottom:.8rem;color:var(--yellow);">'
            '⚡ <b>Modo Demo</b> — odds geradas a partir do histórico de '
            + nome + '. Para odds reais, insira sua API Key da '
            '<a href="https://the-odds-api.com" target="_blank" '
            'style="color:var(--accent);">The Odds API</a> (500 req/mês grátis).'
            '</div>'
        )

    header_html = (
        '<div class="odds-header">'
        + '<div>'
        + '<div class="odds-title">📡 Odds — ' + label_clean + '</div>'
        + '<div class="odds-meta">'
        + str(n_books) + ' casas · Linha mercado: <b style="color:var(--text)">'
        + str(linha_merc) + '</b>' + diff_txt
        + '</div>'
        + '</div>'
        + badge_html
        + '</div>'
    )

    # Grid de casas
    best_over_bk  = melhor_over[1]  if melhor_over  else ""
    best_under_bk = melhor_under[1] if melhor_under else ""

    def fmt_odd(o):
        if o is None: return "—"
        return ("+" + str(o)) if o > 0 else str(o)

    def fmt_dec(o):
        """Converte odd americana para decimal com 2 casas."""
        if o is None: return "—"
        return str(americana_para_decimal(int(o)))

    books_html = '<div class="odds-grid">'
    for bk in bookmakers[:8]:
        is_best_o = bk["bookmaker"] == best_over_bk
        is_best_u = bk["bookmaker"] == best_under_bk
        extra_cls = " best-over" if is_best_o else (" best-under" if is_best_u else "")

        ov  = bk.get("over")
        un  = bk.get("under")

        books_html += (
            '<div class="odds-book' + extra_cls + '">'
            + '<div class="ob-name">' + bk["bookmaker"] + '</div>'
            + '<div class="ob-line">' + str(bk.get("linha", "—")) + '</div>'
            + '<div class="ob-prices">'
            + '<span class="ob-over">▲ ' + fmt_dec(ov) + '</span>'
            + '<span class="ob-under">▼ ' + fmt_dec(un) + '</span>'
            + '</div>'
            + '<div class="ob-decimal">'
            + 'US: <span>' + fmt_odd(ov) + '</span>'
            + ' &nbsp;/&nbsp; <span>' + fmt_odd(un) + '</span>'
            + '</div>'
            + '</div>'
        )
    books_html += '</div>'

    # EV + Vig
    ev_html = ""
    if melhor_over or melhor_under:
        ev_html = '<div class="ev-row">'
        if melhor_over:
            ev     = calcular_ev(prob_historica, melhor_over[0])
            ev_cls = "positive" if ev > 3 else ("negative" if ev < -3 else "neutral")
            dec_o  = fmt_dec(melhor_over[0])
            ev_html += (
                '<div class="ev-box ' + ev_cls + '">'
                + '<div class="ev-val">' + ("+" if ev >= 0 else "") + str(ev) + '%</div>'
                + '<div class="ev-label">EV OVER · '
                + dec_o + ' (' + fmt_odd(melhor_over[0]) + ') '
                + melhor_over[1] + '</div>'
                + '</div>'
            )
        if melhor_under:
            ev_u   = calcular_ev(round(100 - prob_historica, 1), melhor_under[0])
            ev_cls = "positive" if ev_u > 3 else ("negative" if ev_u < -3 else "neutral")
            dec_u  = fmt_dec(melhor_under[0])
            ev_html += (
                '<div class="ev-box ' + ev_cls + '">'
                + '<div class="ev-val">' + ("+" if ev_u >= 0 else "") + str(ev_u) + '%</div>'
                + '<div class="ev-label">EV UNDER · '
                + dec_u + ' (' + fmt_odd(melhor_under[0]) + ') '
                + melhor_under[1] + '</div>'
                + '</div>'
            )
        if melhor_over and melhor_under:
            p_o = americana_para_impliedprob(melhor_over[0])
            p_u = americana_para_impliedprob(melhor_under[0])
            vig = round((p_o + p_u - 1) * 100, 1)
            ev_html += (
                '<div class="ev-box neutral">'
                + '<div class="ev-val">' + str(vig) + '%</div>'
                + '<div class="ev-label">VIG (margem casa)</div>'
                + '</div>'
            )
        ev_html += '</div>'

    nota = (
        '<div style="font-size:.68rem;color:var(--muted);margin-top:.7rem;">'
        + 'Odds exibidas em <b style="color:var(--text)">decimal</b> (principal) '
        + '+ americano entre parênteses. '
        + 'EV calculado com prob. histórica de ' + str(prob_historica) + '% OVER. '
        + 'EV &gt; +3% = valor positivo · VIG = margem embutida pela casa.'
        + ('  <b style="color:var(--yellow)">Odds simuladas — não use para apostas reais.</b>' if is_demo else '')
        + '</div>'
    )

    st.markdown(
        '<div class="odds-card">'
        + header_html + demo_notice + books_html + ev_html + nota
        + '</div>',
        unsafe_allow_html=True,
    )


def calcular_score_confianca(
    df: pd.DataFrame,
    col: str,
    linha: float,
    pred_ml: dict | None,
) -> dict:
    """
    Calcula um Score de Confiança de 0-100 para OVER da linha informada.

    Fatores e pesos:
      1. Frequência Histórica  — até 30 pts  (base histórica)
      2. Previsão ML           — até 25 pts  (modelo preditivo)
      3. Tendência Recente     — até 20 pts  (últimos 5 jogos)
      4. Contexto Home/Away    — até 15 pts  (split de localidade)
      5. Rest Days / B2B       — até 10 pts  (fator de descanso)

    Retorna dict com score, cls, veredicto, breakdown e dados de streak.
    """
    score_total = 0
    breakdown   = {}
    serie       = df[col].dropna()

    # ── 1. FREQUÊNCIA HISTÓRICA (0-30) ───────────────────────
    total = len(serie)
    over  = int((serie > linha).sum())
    prob  = (over / total * 100) if total else 50.0

    if   prob >= 72: pts_hist = 30
    elif prob >= 65: pts_hist = 25
    elif prob >= 58: pts_hist = 20
    elif prob >= 52: pts_hist = 14
    elif prob >= 48: pts_hist = 8
    elif prob >= 40: pts_hist = 4
    else:            pts_hist = 0

    score_total += pts_hist
    breakdown["hist"] = {
        "nome": "Histórico",
        "icon": "📊",
        "pts":  pts_hist,
        "max":  30,
        "desc": f"{prob:.0f}% OVER ({over}/{total}j)",
    }

    # ── 2. PREVISÃO ML (0-25) ────────────────────────────────
    pts_ml = 0
    ml_desc = "Sem previsão"
    if pred_ml and "pts" in pred_ml:
        # usa a stat correspondente se disponível; fallback para PTS
        key_map = {"PTS": "pts", "REB": "reb", "AST": "ast",
                   "BLK": "pts", "STL": "pts", "OREB": "pts",
                   "DREB": "pts", "FANTASY_PTS": "pts"}
        ml_key  = key_map.get(col, "pts")
        ml_data = pred_ml.get(ml_key, {})
        if ml_data and isinstance(ml_data, dict):
            pred_val = ml_data.get("final", ml_data.get("rf"))
            if pred_val is not None:
                diff_pct = (pred_val - linha) / max(linha, 1) * 100
                if   diff_pct >= 15: pts_ml = 25
                elif diff_pct >= 8:  pts_ml = 20
                elif diff_pct >= 3:  pts_ml = 15
                elif diff_pct >= 0:  pts_ml = 10
                elif diff_pct >= -5: pts_ml = 5
                else:                pts_ml = 0
                ml_desc = f"Proj {pred_val} vs linha {linha}"

    score_total += pts_ml
    breakdown["ml"] = {
        "nome": "ML",
        "icon": "🤖",
        "pts":  pts_ml,
        "max":  25,
        "desc": ml_desc,
    }

    # ── 3. TENDÊNCIA RECENTE — últimos 5 jogos (0-20) ────────
    ultimos5 = serie.tail(5)
    streak_resultados = [(v > linha) for v in ultimos5]   # True = OVER
    n_over_5 = sum(streak_resultados)
    pts_trend_map = {5: 20, 4: 15, 3: 10, 2: 5, 1: 2, 0: 0}
    pts_trend = pts_trend_map.get(n_over_5, 0)

    # streak ativa (jogos consecutivos OVER do final)
    streak_ativa = 0
    for r in reversed(streak_resultados):
        if r: streak_ativa += 1
        else: break

    score_total += pts_trend
    breakdown["trend"] = {
        "nome": "Tendência",
        "icon": "📈",
        "pts":  pts_trend,
        "max":  20,
        "desc": f"{n_over_5}/5 OVER recentes" + (f" · {streak_ativa} seguidos" if streak_ativa >= 2 else ""),
    }

    # ── 4. CONTEXTO HOME / AWAY (0-15) ───────────────────────
    pts_local = 7  # neutro por padrão
    local_desc = "Sem dado de local"
    if "HOME" in df.columns:
        # últimos 10 para ter amostra razoável
        df_rec = df.tail(20)
        for flag, nome_loc in [(1, "Casa"), (0, "Fora")]:
            sub = df_rec[df_rec["HOME"] == flag]
            if len(sub) >= 3:
                ov_loc  = int((sub[col] > linha).sum())
                pct_loc = ov_loc / len(sub) * 100
                if   pct_loc >= 65: pts_local = 15
                elif pct_loc >= 55: pts_local = 12
                elif pct_loc >= 48: pts_local = 8
                elif pct_loc >= 40: pts_local = 4
                else:               pts_local = 1
                local_desc = f"{nome_loc}: {pct_loc:.0f}% OVER ({len(sub)}j)"
                break

    score_total += pts_local
    breakdown["local"] = {
        "nome": "Home/Away",
        "icon": "🏠",
        "pts":  pts_local,
        "max":  15,
        "desc": local_desc,
    }

    # ── 5. REST DAYS / B2B (0-10) ────────────────────────────
    pts_rest = 5  # neutro
    rest_desc = "Sem dado de descanso"
    if "REST_DAYS" in df.columns and "B2B" in df.columns:
        media_rest = df[df["REST_DAYS"] >= 2][col].mean() if len(df[df["REST_DAYS"] >= 2]) >= 3 else None
        media_b2b  = df[df["B2B"] == 1][col].mean()       if len(df[df["B2B"] == 1]) >= 3 else None

        if media_rest is not None and media_b2b is not None:
            diff_r_b = media_rest - media_b2b
            if   diff_r_b >= 3 and media_rest > linha: pts_rest = 10
            elif diff_r_b >= 1 and media_rest > linha: pts_rest = 8
            elif diff_r_b >= 0:                        pts_rest = 5
            elif diff_r_b < 0  and media_b2b > linha:  pts_rest = 6
            else:                                       pts_rest = 2
            rest_desc = (
                f"Descansado: {media_rest:.1f} | B2B: {media_b2b:.1f}"
            )
        elif media_rest is not None:
            pts_rest  = 7 if media_rest > linha else 3
            rest_desc = f"C/ descanso: {media_rest:.1f}"

    score_total += pts_rest
    breakdown["rest"] = {
        "nome": "Rest Days",
        "icon": "😴",
        "pts":  pts_rest,
        "max":  10,
        "desc": rest_desc,
    }

    # ── Classificação final ──────────────────────────────────
    score_total = min(100, max(0, score_total))

    if   score_total >= 82:
        cls, veredicto, cor = "over-forte",  "OVER MUITO FORTE",   "#00e676"
    elif score_total >= 68:
        cls, veredicto, cor = "over-mod",    "OVER CONSISTENTE",   "#34d399"
    elif score_total >= 56:
        cls, veredicto, cor = "over-leve",   "LEVE VANTAGEM OVER", "#6ee7b7"
    elif score_total >= 44:
        cls, veredicto, cor = "equilibrado", "EQUILIBRADO",        "#ffd600"
    elif score_total >= 32:
        cls, veredicto, cor = "under-leve",  "LEVE VANTAGEM UNDER","#fca5a5"
    elif score_total >= 20:
        cls, veredicto, cor = "under-mod",   "UNDER CONSISTENTE",  "#f87171"
    else:
        cls, veredicto, cor = "under-forte", "UNDER MUITO FORTE",  "#ff3d57"

    return {
        "score":      score_total,
        "cls":        cls,
        "veredicto":  veredicto,
        "cor":        cor,
        "breakdown":  breakdown,
        "streak":     streak_resultados,
        "streak_ativa": streak_ativa,
        "prob_over":  round(prob, 1),
    }


# ══════════════════════════════════════════════════════════════
# MACHINE LEARNING — RF + XGBoost + IC Bootstrap
# ══════════════════════════════════════════════════════════════

def processar_previsao_ml(
    df: pd.DataFrame,
    min_esperados: float = None,
    defesa_adv: dict = None,
) -> dict | None:
    """
    Treina Random Forest e XGBoost para PTS, REB, AST.

    Features por jogo (9 no total com defesa):
      - Média últimos 5 jogos
      - Média da temporada
      - Média de minutos
      - HOME (1/0)
      - REST_DAYS
      - B2B (1/0)
      - Pontos concedidos pelo adversário/jogo  ← NOVO
      - Ranking defensivo do adversário (1=melhor) ← NOVO
      - Média histórica do jogador vs esse adversário ← NOVO

    Retorna previsão de cada modelo + IC bootstrap.
    """
    try:
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.preprocessing import StandardScaler
        from xgboost import XGBRegressor
        xgb_disponivel = True
    except ImportError:
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.preprocessing import StandardScaler
        xgb_disponivel = False

    if len(df) < 8:
        return None

    # ── Features de defesa do adversário ─────────────────────
    # Se não informadas, usa médias neutras da liga
    usa_defesa = defesa_adv and defesa_adv.get("pts_concedidos")
    pts_conc    = float(defesa_adv.get("pts_concedidos", 112.5)) if usa_defesa else 112.5
    rank_def    = float(defesa_adv.get("rank_def_pts",   15))    if usa_defesa else 15.0
    n_teams     = float(defesa_adv.get("n_teams",        30))    if usa_defesa else 30.0
    pace_adv_val = float(defesa_adv.get("pace_adv", 100.0)) if usa_defesa else 100.0
    # Normaliza rank para [0,1] — 0=elite, 1=fraca
    rank_norm   = (rank_def - 1) / max(n_teams - 1, 1)

    targets = {"PTS": "pts", "REB": "reb", "AST": "ast"}
    resultados = {}

    # Features contextuais para o próximo jogo
    home_prox = df["HOME"].tail(10).mean()
    rest_prox = df["REST_DAYS"].tail(10).mean()
    b2b_prox  = float(df["B2B"].tail(10).mean() > 0.3)

    for col, key in targets.items():
        if col not in df.columns:
            continue

        serie   = df[col].values.astype(float)
        minutos = df["MIN"].values.astype(float) if "MIN" in df.columns else np.full(len(serie), 30.0)
        home    = df["HOME"].values.astype(float)
        rest    = df["REST_DAYS"].values.astype(float)
        b2b     = df["B2B"].values.astype(float)

        min_prox = min_esperados if min_esperados else minutos.mean()

        # Média histórica do jogador vs adversário para esta stat
        hist_vs_adv = float(defesa_adv.get(key, serie.mean())) if defesa_adv and key in defesa_adv else serie.mean()

        X, y = [], []
        for i in range(5, len(serie)):
            X.append([
                serie[i-5:i].mean(),   # média L5
                serie[:i].mean(),      # média temporada
                minutos[:i].mean(),    # média minutos
                home[i],               # home/away
                rest[i],               # rest days
                b2b[i],                # back-to-back
                pts_conc,              # pontos concedidos pelo adv
                rank_norm,             # ranking defensivo normalizado
                hist_vs_adv,           # média histórica vs esse adv
                pace_adv_val,          # ritmo de jogo do adversário
            ])
            y.append(serie[i])

        if len(X) < 5:
            resultados[key] = {"rf": round(float(np.mean(serie[-5:])), 1),
                               "xgb": None, "ci_low": None, "ci_high": None,
                               "ajuste_defesa": None}
            continue

        X_arr, y_arr = np.array(X), np.array(y)
        sc = StandardScaler()
        Xs = sc.fit_transform(X_arr)

        feat_prox = sc.transform([[
            serie[-5:].mean(), serie.mean(), min_prox,
            home_prox, rest_prox, b2b_prox,
            pts_conc, rank_norm, hist_vs_adv, pace_adv_val,
        ]])

        # Random Forest
        rf = RandomForestRegressor(n_estimators=200, max_depth=6, random_state=42)
        rf.fit(Xs, y_arr)
        pred_rf = float(max(0, rf.predict(feat_prox)[0]))

        preds_trees = np.array([t.predict(feat_prox)[0] for t in rf.estimators_])
        ci_low  = round(float(max(0, np.percentile(preds_trees, 10))), 1)
        ci_high = round(float(np.percentile(preds_trees, 90)), 1)

        # XGBoost
        pred_xgb = None
        if xgb_disponivel:
            try:
                xgb = XGBRegressor(
                    n_estimators=200, max_depth=4, learning_rate=0.05,
                    subsample=0.8, colsample_bytree=0.8,
                    random_state=42, verbosity=0,
                )
                xgb.fit(Xs, y_arr)
                pred_xgb = round(float(max(0, xgb.predict(feat_prox)[0])), 1)
            except Exception:
                pred_xgb = None

        if pred_xgb is not None:
            pred_final = round(0.6 * pred_rf + 0.4 * pred_xgb, 1)
        else:
            pred_final = round(pred_rf, 1)

        # Calcula quanto a defesa influenciou
        # (compara com previsão sem defesa usando médias neutras)
        ajuste_defesa = None
        if usa_defesa:
            feat_neutro = sc.transform([[
                serie[-5:].mean(), serie.mean(), min_prox,
                home_prox, rest_prox, b2b_prox,
                112.5, 0.5, serie.mean(), 100.0,  # valores neutros
            ]])
            pred_neutro = float(max(0, rf.predict(feat_neutro)[0]))
            ajuste_defesa = round(pred_final - pred_neutro, 1)

        resultados[key] = {
            "final":          pred_final,
            "rf":             round(pred_rf, 1),
            "xgb":            pred_xgb,
            "ci_low":         ci_low,
            "ci_high":        ci_high,
            "ajuste_defesa":  ajuste_defesa,
        }

    resultados["_xgb_disponivel"] = xgb_disponivel
    resultados["_usa_defesa"]     = usa_defesa
    return resultados


# ══════════════════════════════════════════════════════════════
# GRÁFICOS
# ══════════════════════════════════════════════════════════════

PLOTLY_DARK = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(t=20, b=20, l=0, r=0),
    font=dict(family="Source Sans 3", color="#5a6478"),
)


def grafico_historico(df: pd.DataFrame, col: str, linha: float, label: str, n: int = 15):
    df_plot = df.sort_values("GAME_DATE").tail(n).copy()
    mv       = df_plot[col].rolling(3, min_periods=1).mean()
    media_t  = df[col].mean()
    cores_wl = df_plot["WL"].map({"W": "#00e676", "L": "#ff3d57"}).fillna("#5a6478")

    # Símbolo: triângulo cheio = casa, círculo = fora
    simbolos = df_plot["HOME"].map({1: "triangle-up", 0: "circle"}).fillna("circle")

    fig = go.Figure()
    fig.add_hrect(y0=linha, y1=df_plot[col].max() * 1.15,
                  fillcolor="rgba(0,230,118,0.04)", line_width=0)
    fig.add_hrect(y0=0, y1=linha,
                  fillcolor="rgba(255,61,87,0.04)", line_width=0)
    fig.add_hline(y=linha, line_dash="dash", line_color="#ff6b35", line_width=1.5,
                  annotation_text=f"Linha: {linha}",
                  annotation_font_color="#ff6b35", annotation_font_size=10,
                  annotation_position="bottom right")
    fig.add_hline(y=media_t, line_dash="dot", line_color="rgba(0,212,255,.4)", line_width=1,
                  annotation_text=f"Média: {media_t:.1f}",
                  annotation_font_color="rgba(0,212,255,.7)", annotation_font_size=10)

    # Área
    fig.add_trace(go.Scatter(
        x=df_plot["GAME_DATE"], y=df_plot[col],
        fill="tozeroy", fillcolor="rgba(0,212,255,0.04)",
        line=dict(color="rgba(0,0,0,0)"), showlegend=False, hoverinfo="skip",
    ))

    # Linha + marcadores (símbolo = casa/fora, cor = V/D)
    fig.add_trace(go.Scatter(
        x=df_plot["GAME_DATE"], y=df_plot[col],
        mode="lines+markers", name=label,
        line=dict(color="#00d4ff", width=2),
        marker=dict(
            size=9, color=cores_wl, symbol=simbolos,
            line=dict(color="#080b10", width=1.5),
        ),
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            f"{label}: <b>%{{y}}</b><br>"
            "Resultado: %{customdata[1]}<br>"
            "Local: %{customdata[2]}<br>"
            "Descanso: %{customdata[3]}d"
            "<extra></extra>"
        ),
        customdata=df_plot[["MATCHUP", "WL",
                             df_plot["HOME"].map({1: "🏠 Casa", 0: "✈️ Fora"}).name
                             if "HOME" in df_plot else "WL",
                             "REST_DAYS"]].values
        if "HOME" in df_plot.columns and "REST_DAYS" in df_plot.columns
        else df_plot[["MATCHUP", "WL"]].values,
    ))

    # Média móvel
    fig.add_trace(go.Scatter(
        x=df_plot["GAME_DATE"], y=mv,
        mode="lines", name="Média Móvel (3j)",
        line=dict(color="#ffd600", width=1.5, dash="dot"),
        hovertemplate="MM: <b>%{y:.1f}</b><extra></extra>",
    ))

    fig.update_layout(
        **PLOTLY_DARK, height=300,
        xaxis=dict(showgrid=False, tickformat="%d/%b", tickfont=dict(size=10)),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=10, color="#5a6478")),
        hovermode="x unified",
    )
    return fig


def grafico_distribuicao(df: pd.DataFrame, col: str, linha: float, label: str):
    over_mask = df[col] > linha
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=df[col][~over_mask], name="UNDER",
        marker_color="rgba(255,61,87,0.6)", nbinsx=14, opacity=.9,
    ))
    fig.add_trace(go.Histogram(
        x=df[col][over_mask], name="OVER",
        marker_color="rgba(0,230,118,0.6)", nbinsx=14, opacity=.9,
    ))
    fig.add_vline(x=linha, line_dash="dash", line_color="#ff6b35", line_width=2,
                  annotation_text=f"Linha {linha}",
                  annotation_font_color="#ff6b35", annotation_font_size=10)
    fig.update_layout(
        **PLOTLY_DARK, height=260, barmode="overlay",
        xaxis=dict(showgrid=False, title=label, title_font_color="#5a6478"),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
        legend=dict(orientation="h", y=1.05, x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=10, color="#5a6478")),
    )
    return fig


def grafico_home_away(df: pd.DataFrame, col: str, linha: float, label: str):
    """Boxplot comparando performance em casa vs fora."""
    if "HOME" not in df.columns:
        return None
    casa  = df[df["HOME"] == 1][col]
    fora  = df[df["HOME"] == 0][col]
    fig = go.Figure()
    for vals, nome, cor in [(casa, "🏠 Casa", "#00d4ff"), (fora, "✈️ Fora", "#ff6b35")]:
        fig.add_trace(go.Box(
            y=vals, name=nome,
            marker_color=cor, line_color=cor,
            boxmean=True,
        ))
    fig.add_hline(y=linha, line_dash="dash", line_color="#ffd600", line_width=1.5,
                  annotation_text=f"Linha {linha}",
                  annotation_font_color="#ffd600", annotation_font_size=10)
    fig.update_layout(
        **PLOTLY_DARK, height=280,
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", title=label,
                   title_font_color="#5a6478"),
        xaxis=dict(showgrid=False),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def grafico_rest_impact(df: pd.DataFrame, col: str, label: str):
    """Barras mostrando média por categoria de descanso."""
    if "REST_DAYS" not in df.columns:
        return None

    cats = {
        "B2B (0-1d)":   df[df["REST_DAYS"] <= 1][col],
        "1 dia (2d)":   df[df["REST_DAYS"] == 2][col],
        "Descansado\n(3d+)": df[df["REST_DAYS"] >= 3][col],
    }
    labels, medias, ns = [], [], []
    for lb, vals in cats.items():
        if len(vals) > 0:
            labels.append(lb)
            medias.append(round(vals.mean(), 1))
            ns.append(len(vals))

    cores = ["#ff3d57", "#ffd600", "#00e676"][:len(labels)]
    fig = go.Figure(go.Bar(
        x=labels, y=medias, marker_color=cores,
        text=[f"{m}<br><span style='font-size:10px'>n={n}</span>" for m, n in zip(medias, ns)],
        textposition="outside", textfont=dict(size=11, color="#e8edf5"),
    ))
    fig.update_layout(
        **PLOTLY_DARK, height=240,
        xaxis=dict(showgrid=False, tickfont=dict(size=10)),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", title=f"Média {label}",
                   title_font_color="#5a6478"),
    )
    return fig


def grafico_h2h(sub: pd.DataFrame, col: str, linha: float, adv: str, label: str):
    df_p  = sub.sort_values("GAME_DATE").copy()
    cores = ["#00e676" if v > linha else "#ff3d57" for v in df_p[col]]
    fig   = go.Figure()
    fig.add_trace(go.Bar(
        x=df_p["GAME_DATE"].dt.strftime("%d/%m/%y"),
        y=df_p[col], marker_color=cores,
        text=df_p[col], textposition="outside",
        textfont=dict(size=10, color="#e8edf5"),
        customdata=df_p[["MATCHUP", "SEASON"]].values,
        hovertemplate="<b>%{customdata[1]}</b> — %{customdata[0]}<br>"
                      f"{label}: <b>%{{y}}</b><extra></extra>",
    ))
    fig.add_hline(y=linha, line_dash="dash", line_color="#ff6b35", line_width=1.5)
    fig.update_layout(
        **PLOTLY_DARK, height=240,
        xaxis=dict(showgrid=False, tickfont=dict(size=9)),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
    )
    return fig


def grafico_tendencia_temporadas(ou_data: dict, col: str, label: str):
    temps  = list(ou_data["por_temporada"].keys())
    medias = [ou_data["por_temporada"][t]["media"] for t in temps]
    overs  = [ou_data["por_temporada"][t]["over"]  for t in temps]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=temps, y=medias, name="Média",
        marker_color=["rgba(0,212,255,.6)", "rgba(0,230,118,.6)"],
        text=[f"{m:.1f}" for m in medias], textposition="outside",
        textfont=dict(size=11, color="#e8edf5"), yaxis="y",
    ))
    fig.add_trace(go.Scatter(
        x=temps, y=overs, name="OVER%",
        mode="lines+markers",
        line=dict(color="#ff6b35", width=2),
        marker=dict(size=10, color="#ff6b35"),
        yaxis="y2",
    ))
    fig.update_layout(
        **PLOTLY_DARK, height=250,
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)",
                   title=f"Média {label}", title_font_color="#5a6478"),
        yaxis2=dict(overlaying="y", side="right", range=[0, 100],
                    title="OVER %", title_font_color="#ff6b35",
                    tickfont=dict(color="#ff6b35"), showgrid=False),
        legend=dict(orientation="h", y=1.05, x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=10, color="#5a6478")),
        bargap=.35,
    )
    return fig


# ══════════════════════════════════════════════════════════════
# RENDERIZAÇÃO — componentes
# ══════════════════════════════════════════════════════════════

def render_header(nome: str, info):
    time_nome = info.get("TEAM_NAME", "—") if info is not None else "—"
    posicao   = info.get("POSITION",  "—") if info is not None else "—"
    altura    = info.get("HEIGHT",    "—") if info is not None else "—"
    st.markdown(f"""
    <div class="dash-header">
        <div class="ball">🏀</div>
        <div>
            <h1>NBA <em>Over/Under</em> Analytics <em style="font-size:1rem">PRO</em></h1>
            <div class="sub">
                {get_temporada_anterior()} + {get_temporada_atual()} · 
                nba_api · RF + XGBoost · Home/Away · Rest Days · TS% · Usage Rate
            </div>
        </div>
        <div class="player-tag">
            <div class="pname">{nome}</div>
            <div class="pinfo">{time_nome} · {posicao} · {altura}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_stat_cards(df: pd.DataFrame, usg: dict):
    ts_media = round(df["TS_PCT"].mean() * 100, 1) if "TS_PCT" in df.columns else 0
    medias = {
        "pts":   round(df["PTS"].mean(), 1),
        "reb":   round(df["REB"].mean(), 1),
        "ast":   round(df["AST"].mean(), 1),
        "blk":   round(df["BLK"].mean(), 1),
        "stl":   round(df["STL"].mean(), 1),
        "fg":    round(df["FG_PCT"].mean() * 100, 1) if "FG_PCT" in df.columns else 0,
        "ts":    ts_media,
        "usg":   usg.get("usg_pct", "—"),
        "jogos": len(df),
        "min":   round(df["MIN"].mean(), 1) if "MIN" in df.columns else 0,
        "fan":   round(df["FANTASY_PTS"].mean(), 1) if "FANTASY_PTS" in df.columns else 0,
    }

    temp_labels = " | ".join([
        f"{t}: {round(df[df['SEASON']==t]['PTS'].mean(),1)} pts"
        for t in df["SEASON"].unique()
    ])

    cols = st.columns(8)
    dados = [
        (cols[0], "c-pts", "🔥", "PONTOS",    medias["pts"],  f"FG {medias['fg']}%"),
        (cols[1], "c-reb", "💪", "REBOTES",   medias["reb"],  f"{medias['min']}min/j"),
        (cols[2], "c-ast", "🎯", "ASSIST.",   medias["ast"],  f"{medias['jogos']} jogos"),
        (cols[3], "c-blk", "🛡️", "TOCOS",    medias["blk"],  "por jogo"),
        (cols[4], "c-stl", "✂️", "ROUBADAS", medias["stl"],  "por jogo"),
        (cols[5], "c-fg",  "📊", "FG%",       f"{medias['fg']}%", temp_labels[:20]+"…" if len(temp_labels)>20 else temp_labels),
        (cols[6], "c-ts",  "🎯", "TS%",       f"{medias['ts']}%", "True Shooting"),
        (cols[7], "c-usg", "📈", "USG%",      f"{medias['usg']}%", "Usage Rate"),
    ]
    for col, cls, icon, label, val, sub in dados:
        with col:
            st.markdown(f"""
            <div class="stat-card {cls}">
                <div class="sc-label">{icon} {label}</div>
                <div class="sc-val">{val}</div>
                <div class="sc-sub">{sub}</div>
            </div>
            """, unsafe_allow_html=True)


def render_ou_card(col_nome: str, col_api: str, ou_data: dict, linha: float, veredito: dict):
    prob_over  = ou_data["prob_over"]
    prob_under = ou_data["prob_under"]

    # Splits contextuais em badges
    def badge(label, cls, media, over, jogos):
        if isinstance(media, str):
            return ""
        return (
            f'<span class="ctx-badge {cls}">'
            f'{label}: {media} méd · {over}% OVER ({jogos}j)'
            f'</span>'
        )

    ctx_html = (
        badge("🏠 Casa",      "ctx-home", ou_data.get("media_home"), ou_data.get("over_home"), ou_data.get("jogos_home")) +
        badge("✈️ Fora",      "ctx-away", ou_data.get("media_away"), ou_data.get("over_away"), ou_data.get("jogos_away")) +
        badge("😴 Descansado","ctx-rest", ou_data.get("media_rest"), ou_data.get("over_rest"), ou_data.get("jogos_rest")) +
        badge("🔁 B2B",       "ctx-b2b",  ou_data.get("media_b2b"),  ou_data.get("over_b2b"),  ou_data.get("jogos_b2b"))
    )

    seasons_html = ""
    for temp, td in ou_data["por_temporada"].items():
        seasons_html += (
            f'<div class="adv-row">'
            f'<span class="ak">{temp}</span>'
            f'<span class="av">{td["jogos"]}j · Média {td["media"]} · OVER {td["over"]}%</span>'
            f'</div>'
        )

    st.markdown(f"""
    <div class="ou-card">
        <div class="ou-header">
            <div class="ou-stat-type">{col_nome}</div>
            <div class="ou-linha">Linha: <b style="color:#e8edf5">{linha}</b> &nbsp;·&nbsp;
                {ou_data['total']} jogos &nbsp;·&nbsp; Média {ou_data['media']}
                &nbsp;·&nbsp; L5: {ou_data['media_l5']} &nbsp;·&nbsp; L10: {ou_data['media_l10']}
            </div>
        </div>
        <div style="margin-bottom:.8rem">{ctx_html}</div>
        <div class="ou-bars">
            <div class="ou-bar-wrap">
                <div class="ou-bar-label" style="color:var(--green)">▲ OVER {linha}</div>
                <div class="ou-bar-bg">
                    <div class="ou-bar-fill over" style="width:{prob_over}%">{prob_over:.0f}%</div>
                </div>
            </div>
            <div class="ou-bar-wrap">
                <div class="ou-bar-label" style="color:var(--red)">▼ UNDER {linha}</div>
                <div class="ou-bar-bg">
                    <div class="ou-bar-fill under" style="width:{prob_under}%">{prob_under:.0f}%</div>
                </div>
            </div>
        </div>
        {seasons_html}
        <div class="verdict-box {veredito['cls']}">{veredito['icon']} {veredito['texto']}</div>
    </div>
    """, unsafe_allow_html=True)


def _ml_bloco(d: dict, label: str, xgb_ativo: bool) -> str:
    """Monta HTML de um stat block sem f-string aninhada."""
    if not d or isinstance(d, bool):
        return ""
    final   = str(d.get("final", d.get("rf", "-")))
    rf_val  = str(d.get("rf", "-"))
    xgb_val = d.get("xgb")
    ci_low  = d.get("ci_low")
    ci_high = d.get("ci_high")
    ajuste  = d.get("ajuste_defesa")
    ci_txt  = ("IC 80%: " + str(ci_low) + " - " + str(ci_high)) if ci_low is not None else ""

    # Seta de ajuste defensivo
    ajuste_html = ""
    if ajuste is not None:
        sinal = "▼" if ajuste < 0 else "▲"
        cor   = "#ff3d57" if ajuste < 0 else "#00e676"
        ajuste_html = (
            '<div style="font-size:.65rem;margin-top:.15rem;color:' + cor + ';font-weight:700;">'
            + sinal + ' ' + str(abs(ajuste)) + ' vs sem defesa'
            + '</div>'
        )

    xgb_block = ""
    if xgb_ativo and xgb_val is not None:
        xgb_block = (
            '<div class="ml-model-block">'
            + '<div class="ml-model-name">XGBoost</div>'
            + '<div class="ml-model-val xgb">' + str(xgb_val) + '</div>'
            + '</div>'
        )

    return (
        '<div class="ml-stat">'
        + '<div class="mv">' + final + '</div>'
        + '<div class="mv-ci">' + ci_txt + '</div>'
        + ajuste_html
        + '<div class="ml-label">' + label + '</div>'
        + '<div class="ml-models">'
        + '<div class="ml-model-block">'
        + '<div class="ml-model-name">Random Forest</div>'
        + '<div class="ml-model-val rf">' + rf_val + '</div>'
        + '</div>'
        + xgb_block
        + '</div>'
        + '</div>'
        + '<div class="ml-divider"></div>'
    )


def render_ml_card(pred: dict | None, nome: str, min_esperados: float | None):
    if pred is None:
        st.warning("Dados insuficientes para previsao ML (minimo 8 jogos).")
        return

    xgb_ativo  = bool(pred.get("_xgb_disponivel", False))
    usa_defesa = bool(pred.get("_usa_defesa", False))
    ctx_min    = (" - " + str(int(min_esperados)) + " min esperados") if min_esperados else ""

    if xgb_ativo:
        xgb_badge   = '<span class="ml-badge xgb">XGBoost ativo</span>'
        formula_txt = "Previsao final = RF x60% + XGBoost x40%."
    else:
        xgb_badge   = (
            '<span class="ml-badge" style="background:rgba(255,61,87,.1);'
            'border-color:rgba(255,61,87,.3);color:#ff3d57;">'
            'XGBoost nao instalado - pip install xgboost'
            '</span>'
        )
        formula_txt = "Previsao = 100% Random Forest."

    if usa_defesa:
        def_badge = (
            '<span class="ml-badge" style="background:rgba(255,61,87,.1);'
            'border-color:rgba(255,61,87,.3);color:#ff6b35;">'
            '🛡️ Defesa adversária incluída'
            '</span>'
        )
        formula_txt += " Ajuste defensivo ativo — seta ▼▲ mostra impacto."
    else:
        def_badge = (
            '<span class="ml-badge" style="background:rgba(90,100,120,.15);'
            'border-color:rgba(90,100,120,.3);color:#5a6478;">'
            '🛡️ Sem adversário (informe na sidebar)'
            '</span>'
        )

    # Monta cada bloco antecipadamente como string pura
    b_pts = _ml_bloco(pred.get("pts", {}), "Pontos",       xgb_ativo)
    b_reb = _ml_bloco(pred.get("reb", {}), "Rebotes",      xgb_ativo)
    b_ast = _ml_bloco(pred.get("ast", {}), "Assistencias", xgb_ativo)

    note = (
        '<div class="ml-note" style="margin-left:auto">'
        + 'Features: L5, media temp., minutos, home/away, rest days, B2B.<br>'
        + 'IC 80% via bootstrap (200 arvores).<br>'
        + formula_txt + '<br>'
        + '<b style="color:#e8edf5">' + nome + '</b>' + ctx_min
        + '</div>'
    )

    html = (
        '<div class="ml-card">'
        + '<div>'
        + '<span class="ml-badge">Random Forest</span>'
        + xgb_badge
        + def_badge
        + '<span class="ml-badge" style="background:rgba(0,230,118,.1);'
        + 'border-color:rgba(0,230,118,.3);color:#00e676;">'
        + 'Home/Away - Rest Days</span>'
        + '</div>'
        + '<h3>PROJECAO PARA O PROXIMO JOGO</h3>'
        + '<div class="ml-stats">'
        + b_pts + b_reb + b_ast + note
        + '</div>'
        + '</div>'
    )

    st.markdown(html, unsafe_allow_html=True)


def render_score_confianca(sc: dict, stat_label: str, linha: float):
    """
    Renderiza o card de Score de Confiança.
    Todo o HTML é montado como string pura para evitar
    problemas com f-strings dentro de st.markdown.
    """
    score    = sc["score"]
    cls      = sc["cls"]
    veredicto = sc["veredicto"]
    cor      = sc["cor"]
    breakdown = sc["breakdown"]
    streak   = sc["streak"]          # lista de bool (True=OVER), últimos 5
    streak_ativa = sc["streak_ativa"]
    prob_over = sc["prob_over"]

    # ── Arco SVG (gauge circular) ────────────────────────────
    # circunferência = 2π × r = 2π × 40 ≈ 251.3
    circ  = 251.3
    fill  = round(circ * score / 100, 1)
    gap   = round(circ - fill, 1)
    dasharray  = str(fill) + " " + str(gap)

    dial_html = (
        '<div class="score-dial">'
        + '<svg viewBox="0 0 100 100">'
        + '<circle class="dial-bg" cx="50" cy="50" r="40"></circle>'
        + '<circle class="dial-arc" cx="50" cy="50" r="40"'
        + ' stroke="' + cor + '"'
        + ' stroke-dasharray="' + dasharray + '"'
        + ' stroke-dashoffset="0"></circle>'
        + '</svg>'
        + '<div class="dial-num">'
        + '<span class="sn" style="color:' + cor + '">' + str(score) + '</span>'
        + '<span class="sl">/ 100</span>'
        + '</div>'
        + '</div>'
    )

    # ── Breakdown — 5 fatores ────────────────────────────────
    fatores_html = ""
    for fator in breakdown.values():
        pts  = fator["pts"]
        maxi = fator["max"]
        pct  = round(pts / maxi * 100) if maxi else 0
        # cor da barra: verde se >= 60%, amarelo se >= 40%, vermelho abaixo
        if   pct >= 60: bar_cor = "#00e676"
        elif pct >= 40: bar_cor = "#ffd600"
        else:           bar_cor = "#ff3d57"

        fatores_html += (
            '<div class="score-factor">'
            + '<div class="sf-icon">' + fator["icon"] + '</div>'
            + '<div class="sf-name">' + fator["nome"] + '</div>'
            + '<div class="sf-bar-bg">'
            + '<div class="sf-bar-fill" style="width:' + str(pct) + '%;background:' + bar_cor + '"></div>'
            + '</div>'
            + '<div class="sf-pts" style="color:' + bar_cor + '">' + str(pts) + '</div>'
            + '<div class="sf-max">/ ' + str(maxi) + '</div>'
            + '</div>'
        )

    # ── Streak dots — últimos 5 jogos ───────────────────────
    dots_html = '<div class="score-streak"><span class="ss-label">Últimos 5</span>'
    for idx, over in enumerate(streak):
        age_cls = "" if idx >= len(streak) - 3 else " old"
        if over:
            dots_html += '<div class="streak-dot over' + age_cls + '">O</div>'
        else:
            dots_html += '<div class="streak-dot under' + age_cls + '">U</div>'

    if streak_ativa >= 2:
        dots_html += (
            '<span style="font-size:.7rem;color:#ffd600;margin-left:.5rem;font-weight:700;">'
            + str(streak_ativa) + ' OVER seguidos</span>'
        )
    dots_html += '</div>'

    # ── Subtítulo ────────────────────────────────────────────
    label_clean = stat_label.split(" (")[0]
    sub_txt = (
        label_clean + " &gt; " + str(linha)
        + " &nbsp;&#xB7;&nbsp; "
        + str(prob_over) + "% freq. hist."
        + " &nbsp;&#xB7;&nbsp; Combinando 5 fatores ponderados"
    )

    # ── Monta HTML final ─────────────────────────────────────
    html = (
        '<div class="score-card ' + cls + '">'

        # cabeçalho: dial + meta
        + '<div class="score-header">'
        + dial_html
        + '<div class="score-meta">'
        + '<div class="sm-label">Score de Confiança &mdash; OVER</div>'
        + '<div class="sm-verdict" style="color:' + cor + '">' + veredicto + '</div>'
        + '<div class="sm-sub">' + sub_txt + '</div>'
        + '</div>'
        + '</div>'

        # breakdown dos fatores
        + '<div class="score-breakdown">'
        + fatores_html
        + '</div>'

        # streak
        + dots_html

        + '</div>'
    )

    st.markdown(html, unsafe_allow_html=True)


def render_splits_contextuais(df: pd.DataFrame, col: str, linha: float, label: str):
    """Card com splits detalhados: Home/Away + Rest Days + B2B."""
    if "HOME" not in df.columns:
        return

    st.markdown('<div class="sec-title"><span class="dot"></span> ANÁLISE CONTEXTUAL — HOME · AWAY · REST DAYS</div>',
                unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)

    # Home vs Away
    with c1:
        fig = grafico_home_away(df, col, linha, label)
        if fig:
            st.plotly_chart(fig, width='stretch', config={"displayModeBar": False})

    # Rest days
    with c2:
        fig2 = grafico_rest_impact(df, col, label)
        if fig2:
            st.plotly_chart(fig2, width='stretch', config={"displayModeBar": False})

    # Mini tabela de splits
    with c3:
        splits_data = []
        for loc, flag, emoji in [("Casa", 1, "🏠"), ("Fora", 0, "✈️")]:
            sub = df[df["HOME"] == flag]
            if len(sub) >= 3:
                ov = len(sub[sub[col] > linha])
                splits_data.append({
                    "Contexto": f"{emoji} {loc}",
                    "Jogos": len(sub),
                    "Média": round(sub[col].mean(), 1),
                    "OVER%": f"{round((ov/len(sub))*100,1)}%",
                })
        for ctx, mask, emoji in [("Descansado(3d+)", df["REST_DAYS"] >= 3, "😴"),
                                   ("Normal (2d)", df["REST_DAYS"] == 2, "🕐"),
                                   ("B2B (0-1d)", df["B2B"] == 1, "🔁")]:
            sub = df[mask]
            if len(sub) >= 3:
                ov = len(sub[sub[col] > linha])
                splits_data.append({
                    "Contexto": f"{emoji} {ctx}",
                    "Jogos": len(sub),
                    "Média": round(sub[col].mean(), 1),
                    "OVER%": f"{round((ov/len(sub))*100,1)}%",
                })
        if splits_data:
            df_splits = pd.DataFrame(splits_data)
            st.dataframe(df_splits, width='stretch', hide_index=True, height=250)


def render_adversario_section(df, col, linha, col_nome, label, adv):
    h2h = analisar_adversario(df, col, linha, adv)
    if not h2h["encontrado"]:
        st.warning(f"⚠️ Nenhum jogo encontrado contra **{adv}** nas temporadas analisadas.")
        return

    verd = gerar_veredito(h2h["prob_over"], col, linha)
    seasons_html = ""
    for temp, td in h2h["por_temporada"].items():
        seasons_html += (
            f'<div class="adv-row">'
            f'<span class="ak">{temp}</span>'
            f'<span class="av">{td["jogos"]} jogo(s) · Média {td["media"]}</span>'
            f'</div>'
        )

    col_a, col_b = st.columns([1, 1])
    with col_a:
        st.markdown(f"""
        <div class="adv-card">
            <div class="adv-title">🏀 Histórico vs {adv.upper()}</div>
            <div class="adv-row"><span class="ak">Jogos H2H</span><span class="av">{h2h['jogos']}</span></div>
            <div class="adv-row"><span class="ak">Média {label} vs {adv}</span><span class="av">{h2h['media']}</span></div>
            <div class="adv-row"><span class="ak">OVER {linha}</span><span class="av" style="color:var(--green)">{h2h['prob_over']}%</span></div>
            <div class="adv-row"><span class="ak">UNDER {linha}</span><span class="av" style="color:var(--red)">{h2h['prob_under']}%</span></div>
            {seasons_html}
            <div class="verdict-box {verd['cls']}" style="margin-top:.7rem">
                {verd['icon']} {verd['texto']}
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_b:
        mask    = df["MATCHUP"].str.contains(adv, case=False, na=False)
        sub_all = df[mask].sort_values("GAME_DATE")
        if not sub_all.empty:
            st.markdown('<div class="sec-title"><span class="dot"></span> Jogos H2H</div>',
                        unsafe_allow_html=True)
            fig = grafico_h2h(sub_all, col, linha, adv, label)
            st.plotly_chart(fig, width='stretch', config={"displayModeBar": False})

    if not h2h["ultimos"].empty:
        st.markdown('<div class="sec-title"><span class="dot"></span> Últimos Jogos H2H</div>',
                    unsafe_allow_html=True)
        tab = h2h["ultimos"].copy()
        tab["GAME_DATE"] = tab["GAME_DATE"].dt.strftime("%d/%m/%Y")
        tab.columns = ["Data", "Temporada", "Confronto", "Resultado", label]
        st.dataframe(tab, width='stretch', hide_index=True)


def render_defesa_time(adv: str, stat_col: str, linha: float):
    team_id = encontrar_id_time(adv)
    if not team_id:
        st.warning(f"Time '{adv}' não encontrado.")
        return

    temporada_atual = get_temporada_atual()
    with st.spinner(f"Analisando {adv}..."):
        dados = buscar_defesa_adversario(team_id, temporada_atual)

    if not dados:
        st.info(f"Sem dados de {temporada_atual} para {adv}.")
        return

    st.markdown(f"""
    <div class="adv-card">
        <div class="adv-title">🛡️ {adv.upper()} — Análise Defensiva ({temporada_atual})</div>
        <div class="adv-row"><span class="ak">Classificação</span><span class="av">{dados.get('def_label', '—')}</span></div>
        <div class="adv-row"><span class="ak">Pts concedidos/jogo</span><span class="av">{dados.get('pts_concedidos', '—')}</span></div>
        <div class="adv-row"><span class="ak">Reb concedidos/jogo</span><span class="av">{dados.get('reb_concedidos', '—')}</span></div>
        <div class="adv-row"><span class="ak">Ast concedidas/jogo</span><span class="av">{dados.get('ast_concedidos', '—')}</span></div>
        <div class="adv-row"><span class="ak">Ranking defensivo</span><span class="av">{dados.get('rank_def_pts', '—')}º/{dados.get('n_teams', 30)}</span></div>
        <div class="adv-row"><span class="ak">Forma recente</span><span class="av">{dados.get('forma', '—')}</span></div>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════

def configurar_sidebar():
    with st.sidebar:
        st.markdown("""
        <div style="font-family:'Oswald',sans-serif;font-size:1.4rem;font-weight:700;
                    color:#00d4ff;letter-spacing:1px;margin-bottom:1.2rem;">
            🏀 NBA OU Analytics PRO
        </div>
        """, unsafe_allow_html=True)

        st.markdown("#### 👤 Jogador")
        _lista_jogadores = sorted(PLAYERS_CURADOS.keys())
        _default_idx = _lista_jogadores.index("Nikola Jokic") if "Nikola Jokic" in _lista_jogadores else 0
        jogador_nome = st.selectbox(
            "Selecionar jogador",
            _lista_jogadores,
            index=_default_idx,
            label_visibility="collapsed",
        )
        player_id = PLAYERS_CURADOS[jogador_nome]

        st.markdown("---")
        st.markdown("#### 📊 Estatística & Linha O/U")
        stat_label = st.selectbox("Estatística para análise O/U", list(STAT_COLS.keys()))
        stat_col   = STAT_COLS[stat_label]

        linha_sugerida = {
            "PTS": 20.5, "REB": 7.5, "OREB": 1.5, "DREB": 6.5,
            "AST": 5.5, "BLK": 1.5, "STL": 1.5, "FANTASY_PTS": 35.5,
        }.get(stat_col, 10.5)
        linha = st.number_input("Linha Over/Under", value=linha_sugerida, step=0.5, min_value=0.5)

        st.markdown("---")
        st.markdown("#### 📅 Temporadas")
        _atual    = get_temporada_atual()
        _anterior = get_temporada_anterior()
        t_anterior = st.checkbox(_anterior, value=True)
        t_atual    = st.checkbox(f"{_atual} ⚡", value=True)
        temporadas = []
        if t_anterior: temporadas.append(_anterior)
        if t_atual:    temporadas.append(_atual)
        if not temporadas:
            st.warning("Selecione ao menos uma temporada.")
            temporadas = [_atual]

        st.markdown("---")
        st.markdown("#### 🤖 Previsão ML")
        usar_min = st.checkbox("Informar minutos esperados", value=False)
        min_esperados = None
        if usar_min:
            min_esperados = st.slider("Minutos esperados no próximo jogo", 10, 48, 32, 1)

        st.markdown("---")
        st.markdown("#### 🏀 Adversário (opcional)")
        usar_adv  = st.checkbox("Analisar contra adversário", value=False)
        adversario = None
        if usar_adv:
            adversario = st.text_input(
                "Abreviação do time (ex: LAL, BOS, GSW)", placeholder="LAL"
            ).upper().strip()

        st.markdown("---")
        st.markdown("#### 📡 Odds em Tempo Real")
        st.markdown(
            '<div style="font-size:.72rem;color:#5a6478;line-height:1.6;margin-bottom:.5rem;">'
            'API gratuita: <a href="https://the-odds-api.com" target="_blank" '
            'style="color:#00d4ff;">the-odds-api.com</a><br>'
            '500 req/mês no plano free.</div>',
            unsafe_allow_html=True,
        )
        odds_api_key = st.text_input(
            "Chave API (The Odds API)",
            type="password",
            placeholder="Cole sua API key aqui...",
            label_visibility="collapsed",
        ).strip()

        st.markdown("---")
        st.markdown("#### ⚔️ Comparar com Jogador")
        usar_comp = st.checkbox("Ativar comparação", value=False)
        jogador_comp_nome = None
        jogador_comp_id   = None
        if usar_comp:
            opcoes_comp = [j for j in sorted(PLAYERS_CURADOS.keys()) if j != jogador_nome]
            jogador_comp_nome = st.selectbox(
                "Jogador para comparar",
                opcoes_comp,
                index=opcoes_comp.index("LeBron James") if "LeBron James" in opcoes_comp else 0,
                label_visibility="collapsed",
            )
            jogador_comp_id = PLAYERS_CURADOS[jogador_comp_nome]

        st.markdown("---")
        n_jogos = st.slider("Jogos no gráfico histórico", 5, 30, 15, 1)

        st.markdown("""
        <div style="font-size:.7rem;color:#2d3748;line-height:1.9;margin-top:.5rem;">
        <b style="color:#3d4a60;">Features ML (10)</b><br>
        L5 · Média Temp. · Minutos<br>
        Home/Away · Rest Days · B2B<br>
        Defesa adversária · H2H<br>
        Pace adversário · Ranking def.<br><br>
        <b style="color:#3d4a60;">Estilo de Jogo</b><br>
        Perímetro · Atacante<br>
        Playmaker · Interior · Versátil<br><br>
        <b style="color:#3d4a60;">Matchup</b><br>
        Vuln. 3pts · FT · AST<br>
        Pace · OffRtg · DefRtg<br><br>
        <b style="color:#3d4a60;">Modelos</b><br>
        Random Forest + XGBoost<br>
        IC 80% via Bootstrap<br><br>
        <b style="color:#3d4a60;">Odds</b><br>
        The Odds API · EV · Vig
        </div>
        """, unsafe_allow_html=True)

        return (player_id, jogador_nome, stat_col, stat_label,
                float(linha), temporadas, adversario, n_jogos, min_esperados,
                jogador_comp_id, jogador_comp_nome, odds_api_key)


def render_estilo_jogador(stats_adv: dict, nome: str):
    """Card de estilo de jogo com barras de distribuição."""
    estilo = stats_adv.get("estilo", {})
    if not estilo:
        return

    info_prim = estilo.get("info_prim", {})
    info_sec  = estilo.get("info_sec",  {})
    scores    = estilo.get("scores",    {})
    cor_prim  = info_prim.get("cor", "#00d4ff")
    lbl_prim  = info_prim.get("label", "—")
    lbl_sec   = info_sec.get("label",  "")
    desc_prim = info_prim.get("desc",  "")

    CORES_ESTILO = {
        "perimetro": "#00d4ff",
        "atacante":  "#ff6b35",
        "playmaker": "#00e676",
        "interior":  "#c084fc",
        "versatil":  "#ffd600",
    }
    NOMES_ESTILO = {
        "perimetro": "Perímetro",
        "atacante":  "Atacante",
        "playmaker": "Playmaker",
        "interior":  "Interior",
        "versatil":  "Versátil",
    }

    # Barras de score
    barras_html = ""
    for tipo, pct in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        cor = CORES_ESTILO.get(tipo, "#5a6478")
        lbl = NOMES_ESTILO.get(tipo, tipo)
        barras_html += (
            '<div class="estilo-bar-row">'
            + '<div class="estilo-bar-label">' + lbl + '</div>'
            + '<div class="estilo-bar-bg">'
            + '<div class="estilo-bar-fill" style="width:' + str(pct) + '%;background:' + cor + '"></div>'
            + '</div>'
            + '<div class="estilo-bar-pct" style="color:' + cor + '">' + str(pct) + '%</div>'
            + '</div>'
        )

    # Mini stats de contexto
    pct_3  = estilo.get("pct_3",  0)
    fta    = estilo.get("fta_pg", 0)
    ast_pg = estilo.get("ast_pg", 0)
    reb_pg = estilo.get("reb_pg", 0)
    usg    = stats_adv.get("usg_pct") or stats_adv.get("usg_adv", 0) or 0
    pace   = stats_adv.get("pace_adv") or stats_adv.get("pace", 0) or 0

    ctx_html = (
        '<div style="display:flex;gap:1rem;flex-wrap:wrap;margin-top:.7rem;'
        'padding-top:.7rem;border-top:1px solid var(--border);">'
        + _stat_mini("3PA/j",    str(estilo.get("fta_pg", fta)),  "#00d4ff")
        + _stat_mini("3P %atk",  str(pct_3) + "%",                "#00d4ff")
        + _stat_mini("FTA/j",    str(fta),                         "#ff6b35")
        + _stat_mini("AST/j",    str(ast_pg),                      "#00e676")
        + _stat_mini("USG%",     str(usg) + "%",                   "#f472b6")
        + '</div>'
    )

    sec_html = (
        ' &nbsp;<span style="font-size:.75rem;color:var(--muted)">+ ' + lbl_sec + '</span>'
        if lbl_sec else ""
    )

    html = (
        '<div class="estilo-card">'
        + '<div style="font-size:.7rem;font-weight:700;letter-spacing:2.5px;'
        + 'text-transform:uppercase;color:var(--muted);margin-bottom:.5rem;">Estilo de Jogo</div>'
        + '<div class="estilo-badge" style="background:' + cor_prim + '22;border:1px solid '
        + cor_prim + '55;color:' + cor_prim + '">'
        + lbl_prim + sec_html
        + '</div>'
        + '<div style="font-size:.78rem;color:var(--muted);margin-bottom:.7rem;">' + desc_prim + '</div>'
        + barras_html
        + ctx_html
        + '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_matchup_vantagem(estilo: dict, vuln: dict, pace: dict, nome: str, adv: str):
    """
    Analisa se o estilo do jogador explora as vulnerabilidades defensivas do adversário.
    Mostra vantagem/desvantagem de matchup com explicação contextual.
    """
    if not estilo or not vuln:
        return

    tipo_prim = estilo.get("tipo_prim", "versatil")
    scores    = estilo.get("scores",    {})
    info_prim = estilo.get("info_prim", {})
    cor_prim  = info_prim.get("cor", "#5a6478")

    # Mapeia estilo do jogador para vulnerabilidade do adversário
    matchup_map = {
        "perimetro": ("vuln_3",  "cor_3",  "fg3_pct_conc", "fg3a_conc", "rank_3",
                      "3pts", "Arremessos de 3"),
        "atacante":  ("vuln_ft", "cor_ft", "fta_conc",     None,        "rank_ft",
                      "penetração", "Penetrações/FT"),
        "playmaker": ("vuln_ast","cor_ast","ast_conc",      None,        "rank_ast",
                      "criação de jogadas", "Jogadas criadas"),
        "interior":  ("vuln_ft", "cor_ft", "fta_conc",     None,        "rank_ft",
                      "jogo no garrafão", "Jogo interior/FT"),
        "versatil":  ("vuln_3",  "cor_3",  "fg3_pct_conc", None,        "rank_3",
                      "múltiplos aspectos", "Múltiplos"),
    }

    vuln_key, cor_key, stat_key, stat2_key, rank_key, tipo_txt, tipo_lbl = (
        matchup_map.get(tipo_prim, matchup_map["versatil"])
    )

    vuln_label = vuln.get(vuln_key, "—")
    vuln_cor   = vuln.get(cor_key,  "#5a6478")
    stat_val   = vuln.get(stat_key, "—")
    rank_val   = vuln.get(rank_key)
    n_teams    = vuln.get("n_teams", 30)

    # Score de vantagem (0-100)
    vantagem_score = 0
    if rank_val and n_teams:
        vantagem_score = round(rank_val / n_teams * 100)  # maior rank = mais vulnerável

    if   vantagem_score >= 70: vant_cls, vant_txt = "alta",  "✅ MATCHUP FAVORÁVEL"
    elif vantagem_score >= 45: vant_cls, vant_txt = "media", "⚠️ MATCHUP NEUTRO"
    else:                      vant_cls, vant_txt = "baixa", "⛔ MATCHUP DIFÍCIL"

    # Pace influence
    pace_txt = ""
    if pace:
        pace_val   = pace.get("pace", 0)
        pace_label = pace.get("pace_label", "")
        pace_cor   = pace.get("pace_cor",   "#ffd600")
        rank_pace  = pace.get("rank_pace")
        n_p        = pace.get("n_teams", 30)
        rank_pace_txt = (" — " + str(rank_pace) + "º/" + str(n_p)) if rank_pace else ""
        pace_txt = (
            '<div class="matchup-row">'
            + '<div class="matchup-icon">⏱️</div>'
            + '<div class="matchup-label">Ritmo de jogo (Pace)</div>'
            + '<div class="matchup-val">'
            + '<span style="color:' + pace_cor + '">' + pace_label + '</span>'
            + ' — ' + str(pace_val) + rank_pace_txt + '</div>'
            + '</div>'
        )

    # Off/Def rating do adversário
    off_r = pace.get("off_rating", "—") if pace else "—"
    def_r = pace.get("def_rating", "—") if pace else "—"

    rank_txt = (str(rank_val) + "º/" + str(n_teams)) if rank_val else "—"

    html = (
        '<div class="matchup-card" style="background:' + vuln_cor + '0d;border-color:' + vuln_cor + '40;">'
        + '<div style="font-size:.7rem;font-weight:700;letter-spacing:2.5px;text-transform:uppercase;'
        + 'color:var(--muted);margin-bottom:.6rem;">Análise de Matchup — '
        + nome + ' vs ' + adv.upper() + '</div>'

        + '<div class="matchup-row">'
        + '<div class="matchup-icon">' + info_prim.get("label", "")[:2] + '</div>'
        + '<div class="matchup-label">Estilo primário do jogador</div>'
        + '<div class="matchup-val" style="color:' + cor_prim + '">' + info_prim.get("label", "—") + '</div>'
        + '</div>'

        + '<div class="matchup-row">'
        + '<div class="matchup-icon">🛡️</div>'
        + '<div class="matchup-label">Vulnerabilidade adversário (' + tipo_lbl + ')</div>'
        + '<div class="matchup-val">'
        + '<span class="matchup-tag" style="background:' + vuln_cor + '20;border:1px solid '
        + vuln_cor + '50;color:' + vuln_cor + '">' + vuln_label + '</span>'
        + ' &nbsp;Rank: ' + rank_txt + '</div>'
        + '</div>'

        + '<div class="matchup-row">'
        + '<div class="matchup-icon">📊</div>'
        + '<div class="matchup-label">Stat concedida (' + tipo_lbl + ')</div>'
        + '<div class="matchup-val">' + str(stat_val) + '</div>'
        + '</div>'

        + pace_txt

        + '<div class="matchup-row">'
        + '<div class="matchup-icon">⚡</div>'
        + '<div class="matchup-label">OffRtg / DefRtg adversário</div>'
        + '<div class="matchup-val">' + str(off_r) + ' / ' + str(def_r) + '</div>'
        + '</div>'

        + '<div class="vantagem-banner ' + vant_cls + '">'
        + vant_txt + ' &nbsp;·&nbsp; Score ' + str(vantagem_score) + '/100'
        + '</div>'
        + '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_defesa_card(defesa: dict, adv: str, h2h: dict):
    """Card de análise defensiva do adversário com histórico H2H."""
    if not defesa:
        st.info(f"Sem dados defensivos para **{adv}**. Tente outra abreviação.")
        return

    cor   = defesa.get("def_cor",   "#ffd600")
    label = defesa.get("def_label", "Defesa MEDIA")
    rank  = defesa.get("rank_def_pts")
    n_t   = defesa.get("n_teams", 30)
    nome  = defesa.get("team_name", adv.upper())
    rank_txt = (str(rank) + "o/" + str(n_t)) if rank else "sem ranking"

    h2h_html = ""
    if h2h and h2h.get("jogos", 0) > 0:
        j   = h2h["jogos"]
        pts = h2h.get("pts", "-")
        reb = h2h.get("reb", "-")
        ast = h2h.get("ast", "-")
        h2h_html = (
            '<div style="margin-top:.8rem;padding-top:.8rem;border-top:1px solid var(--border);">'
            '<div style="font-size:.7rem;font-weight:700;letter-spacing:2px;'
            'text-transform:uppercase;color:var(--muted);margin-bottom:.5rem;">'
            'Historico vs ' + adv.upper() + ' (' + str(j) + ' jogos)</div>'
            '<div style="display:flex;gap:1.5rem;flex-wrap:wrap;">'
            + _stat_mini("PTS", str(pts), "#f05c2c")
            + _stat_mini("REB", str(reb), "#3b82f6")
            + _stat_mini("AST", str(ast), "#10b981")
            + '</div></div>'
        )

    html = (
        '<div class="adv-card" style="border-left:3px solid ' + cor + ';margin-bottom:1rem;">'
        + '<div class="adv-title" style="color:' + cor + '">Defesa — ' + nome + '</div>'
        + '<div class="adv-row"><span class="ak">Classificacao</span>'
        + '<span class="av" style="color:' + cor + '">' + label + '</span></div>'
        + '<div class="adv-row"><span class="ak">Ranking pts concedidos</span>'
        + '<span class="av">' + rank_txt + ' na liga</span></div>'
        + '<div class="adv-row"><span class="ak">Pts concedidos/jogo</span>'
        + '<span class="av">' + str(defesa.get("pts_concedidos", "-")) + '</span></div>'
        + '<div class="adv-row"><span class="ak">Reb concedidos/jogo</span>'
        + '<span class="av">' + str(defesa.get("reb_concedidos", "-")) + '</span></div>'
        + '<div class="adv-row"><span class="ak">Ast concedidas/jogo</span>'
        + '<span class="av">' + str(defesa.get("ast_concedidos", "-")) + '</span></div>'
        + '<div class="adv-row"><span class="ak">Forma recente</span>'
        + '<span class="av">' + str(defesa.get("forma", "-")) + '</span></div>'
        + h2h_html
        + '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _stat_mini(label, val, cor):
    return (
        '<div style="text-align:center;">'
        + '<div style="font-family:Oswald,sans-serif;font-size:1.5rem;font-weight:700;'
        + 'color:' + cor + ';line-height:1;">' + str(val) + '</div>'
        + '<div style="font-size:.65rem;font-weight:600;letter-spacing:1.5px;'
        + 'text-transform:uppercase;color:var(--muted);">' + label + '</div>'
        + '</div>'
    )


def _render_tabela_conversao():
    """Tabela de referência rápida: decimal ↔ americana ↔ prob. implícita."""
    referencia = [
        (1.50, -200, 66.7),
        (1.67, -149, 59.9),
        (1.80, -125, 55.6),
        (1.83, -120, 54.5),
        (1.85, -118, 54.1),
        (1.90, -111, 52.6),
        (1.95, -105, 51.3),
        (2.00, +100, 50.0),
        (2.05, +105, 48.8),
        (2.10, +110, 47.6),
        (2.20, +120, 45.5),
        (2.50, +150, 40.0),
        (3.00, +200, 33.3),
    ]
    with st.expander("📖 Tabela de conversão: Decimal ↔ Americana ↔ Prob. Implícita", expanded=False):
        df_conv = pd.DataFrame(referencia, columns=["Decimal", "Americana", "Prob. Implícita (%)"])
        df_conv["Americana"] = df_conv["Americana"].apply(
            lambda x: ("+" + str(x)) if x > 0 else str(x)
        )
        df_conv["Prob. Implícita (%)"] = df_conv["Prob. Implícita (%)"].apply(
            lambda x: str(x) + "%"
        )

        def highlight_common(row):
            # Destaca a linha 1.85 que o usuário usa
            if row["Decimal"] == 1.85:
                return ["background-color: rgba(0,212,255,.12); color: #00d4ff; font-weight:700"] * 3
            return [""] * 3

        styled = (
            df_conv.style
            .apply(highlight_common, axis=1)
            .set_properties(**{
                "background-color": "#0e1219",
                "color": "#9aa3b2",
                "border": "1px solid rgba(255,255,255,0.05)",
                "font-size": "0.82rem",
                "text-align": "center",
            })
            .set_table_styles([{"selector": "th", "props": [
                ("background-color", "#141922"), ("color", "#5a6478"),
                ("font-size", "0.72rem"), ("letter-spacing", "1.5px"),
                ("text-transform", "uppercase"), ("text-align", "center"),
            ]}])
        )
        st.dataframe(styled, width='stretch', hide_index=True)
        st.caption("Linha azul = odd 1.85 (seu formato habitual). Fórmula: decimal < 2.0 → americana = -(100÷(decimal-1)) | decimal ≥ 2.0 → americana = (decimal-1)×100")


def _render_grafico_odds(books: list, linha: float):
    """Gráfico comparativo de linhas e odds entre casas."""
    if not books:
        return
    nomes_bk   = [b["bookmaker"] for b in books]
    linhas_bk  = [b.get("linha", 0) or 0 for b in books]
    odds_over  = [b.get("over",  0) or 0 for b in books]
    odds_under = [b.get("under", 0) or 0 for b in books]

    st.markdown(
        '<div class="sec-title" style="margin-top:1rem">'
        '<span class="dot"></span> COMPARATIVO DE LINHAS E ODDS POR CASA</div>',
        unsafe_allow_html=True,
    )
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Linha O/U", x=nomes_bk, y=linhas_bk,
        marker_color="rgba(0,212,255,.6)",
        text=[str(l) for l in linhas_bk], textposition="outside",
        textfont=dict(size=10, color="#e8edf5"), yaxis="y",
    ))
    fig.add_trace(go.Scatter(
        name="Odd OVER", x=nomes_bk, y=odds_over,
        mode="lines+markers", line=dict(color="#00e676", width=2),
        marker=dict(size=8), yaxis="y2",
    ))
    fig.add_trace(go.Scatter(
        name="Odd UNDER", x=nomes_bk, y=odds_under,
        mode="lines+markers", line=dict(color="#ff3d57", width=2, dash="dot"),
        marker=dict(size=8), yaxis="y2",
    ))
    fig.add_hline(
        y=linha, line_dash="dash", line_color="#ffd600",
        annotation_text="Sua linha: " + str(linha),
        annotation_font_color="#ffd600", annotation_font_size=10,
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=20, b=20, l=0, r=0), height=300,
        xaxis=dict(showgrid=False, tickfont=dict(size=9)),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)",
                   title="Linha", title_font_color="#5a6478"),
        yaxis2=dict(overlaying="y", side="right", title="Odd (americana)",
                    title_font_color="#9aa3b2", tickfont=dict(color="#9aa3b2"),
                    showgrid=False),
        legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)",
                    font=dict(size=10, color="#9aa3b2")),
        barmode="group", bargap=0.3, hovermode="x unified",
    )
    st.plotly_chart(fig, width='stretch', config={"displayModeBar": False})
    st.caption(
        "Odds em formato americano. EV > +3% = valor positivo com base no histórico. "
        "Não é garantia de lucro."
    )


# ══════════════════════════════════════════════════════════════
# MAIN — DASHBOARD
# ══════════════════════════════════════════════════════════════

def renderizar_dashboard():
    (player_id, nome, stat_col, stat_label,
     linha, temporadas, adversario, n_jogos,
     min_esperados, jogador_comp_id, jogador_comp_nome,
     odds_api_key) = configurar_sidebar()

    # ── Busca de dados ─────────────────────────────────────
    with st.spinner(f"⏳ Carregando dados de {nome} ({', '.join(temporadas)})..."):
        df   = buscar_todas_temporadas(player_id, temporadas)
        info = buscar_info_jogador(player_id)

    with st.spinner("📊 Buscando stats avançadas..."):
        stats_adv = buscar_stats_avancadas(player_id, get_temporada_atual())
        usg = {
            "usg_pct": stats_adv.get("usg_adv") or stats_adv.get("usg_pct"),
            "pace":    stats_adv.get("pace_adv") or stats_adv.get("pace"),
            "pie":     stats_adv.get("pie"),
        }

    if df.empty:
        st.error(f"❌ Sem dados para **{nome}** nas temporadas selecionadas.")

        # Diagnóstico automático de conexão
        with st.spinner("🔍 Testando conexão com stats.nba.com..."):
            ok, msg = testar_conexao_nba()

        if not ok:
            st.warning(f"⚠️ **Problema de conexão:** {msg}")
            st.markdown("""
            **Possíveis causas e soluções:**

            1. **Rede corporativa/VPN bloqueando stats.nba.com**
               → Tente em outra rede (Wi-Fi pessoal ou hotspot do celular)

            2. **Firewall do Windows bloqueando Python**
               → Abra o *Windows Defender Firewall* → Permitir um aplicativo → adicione `python.exe`

            3. **stats.nba.com fora do ar temporariamente**
               → Aguarde alguns minutos e tente novamente

            4. **Teste manual no CMD:**
               ```
               python -c "from nba_api.stats.static import players; print(len(players.get_active_players()))"
               ```
               Se retornar um número → API OK. Se der erro → problema de rede.
            """)
        else:
            st.info("✅ Conexão com stats.nba.com OK. Tente desmarcar a temporada **2025-26** e usar apenas **2024-25**, ou aguarde alguns segundos e recarregue a página.")
            st.markdown("**Dica:** O `stats.nba.com` às vezes aplica rate-limit. Aguarde 30 segundos e tente novamente.")
        return

    # ── Busca jogador de comparação ───────────────────────
    df_comp = pd.DataFrame()
    if jogador_comp_id:
        with st.spinner(f"⏳ Carregando dados de {jogador_comp_nome}..."):
            df_comp = buscar_todas_temporadas(jogador_comp_id, temporadas)

    label_curto = stat_label.split(" (")[0]

    # ── Header ───────────────────────────────────────────
    render_header(nome, info)

    # ── Cards de médias + TS% + Usage Rate ───────────────
    st.markdown('<div class="sec-title"><span class="dot"></span> MÉDIAS DA TEMPORADA</div>',
                unsafe_allow_html=True)
    render_stat_cards(df, usg)

    # ── Alertas de Tendência ──────────────────────────────
    if stat_col in df.columns:
        alertas = calcular_alertas_tendencia(df, stat_col, linha)
        render_alertas_tendencia(alertas, nome)

    # ── Busca dados defensivos do adversário para o ML ────
    defesa_adv  = {}
    h2h_defesa  = {}
    pace_adv    = {}
    vuln_adv    = {}
    if adversario:
        with st.spinner(f"🛡️ Analisando defesa de {adversario}..."):
            team_id_adv = encontrar_id_time(adversario)
            if team_id_adv:
                defesa_adv = buscar_defesa_adversario(team_id_adv)
                pace_adv   = buscar_pace_adversario(team_id_adv)
                vuln_adv   = buscar_vulnerabilidade_estilo(team_id_adv)
                h2h_defesa = buscar_historico_vs_adversario(
                    player_id, adversario, temporadas
                )
                # Injeta Pace e H2H nas features do ML
                if pace_adv.get("pace"):
                    defesa_adv["pace_adv"] = pace_adv["pace"]
                for k in ["pts", "reb", "ast"]:
                    if k in h2h_defesa:
                        defesa_adv[k] = h2h_defesa[k]

    # ── ML Projection (com defesa se disponível) ─────────
    with st.spinner("🤖 Calculando previsões ML..."):
        pred_ml = processar_previsao_ml(df, min_esperados, defesa_adv or None)
    render_ml_card(pred_ml, nome, min_esperados)

    # ── Estilo de Jogo ────────────────────────────────────
    if stats_adv.get("estilo"):
        col_estilo, col_matchup = st.columns([1, 1])
        with col_estilo:
            render_estilo_jogador(stats_adv, nome)
        with col_matchup:
            if adversario and vuln_adv:
                render_matchup_vantagem(
                    stats_adv.get("estilo", {}),
                    vuln_adv, pace_adv, nome, adversario,
                )
            else:
                st.markdown(
                    '<div class="estilo-card" style="text-align:center;padding:2rem;color:var(--muted);">'
                    '🛡️ Ative <b style="color:var(--text)">Adversário</b> na sidebar<br>'
                    'para ver a análise de matchup de estilo vs defesa.</div>',
                    unsafe_allow_html=True,
                )

    # ── Score de Confiança ───────────────────────────────
    if stat_col in df.columns:
        sc = calcular_score_confianca(df, stat_col, linha, pred_ml)
        render_score_confianca(sc, stat_label, linha)

    # ── Abas ─────────────────────────────────────────────
    tabs_labels = [
        f"📈 Over/Under — {label_curto}",
        "🏠 Home · Away · Rest Days",
        "🎲 Monte Carlo",
        "📡 Odds ao Vivo",
        "🎯 Estilo & Matchup",
        "🏀 Adversário H2H",
        "📊 Histórico Completo",
        "📋 Tabela de Dados",
    ]
    if jogador_comp_id:
        tabs_labels.append(f"⚔️ vs {jogador_comp_nome}")

    tabs = st.tabs(tabs_labels)
    tab1, tab2, tab_mc, tab_odds, tab_estilo, tab3, tab4, tab5 = tabs[:8]
    tab_cmp = tabs[8] if jogador_comp_id else None

    # ── TAB 1: OVER/UNDER ────────────────────────────────
    with tab1:
        if stat_col not in df.columns:
            st.error(f"Coluna {stat_col} não encontrada.")
        else:
            ou_data  = calcular_ou(df, stat_col, linha)
            veredito = gerar_veredito(ou_data["prob_over"], stat_col, linha)
            render_ou_card(stat_label, stat_col, ou_data, linha, veredito)

            col_g1, col_g2 = st.columns([2, 1])
            with col_g1:
                st.markdown(f'<div class="sec-title"><span class="dot"></span> HISTÓRICO — ÚLTIMOS {n_jogos} JOGOS</div>',
                            unsafe_allow_html=True)
                st.plotly_chart(grafico_historico(df, stat_col, linha, label_curto, n_jogos),
                                width='stretch', config={"displayModeBar": False})
            with col_g2:
                st.markdown('<div class="sec-title"><span class="dot"></span> DISTRIBUIÇÃO</div>',
                            unsafe_allow_html=True)
                st.plotly_chart(grafico_distribuicao(df, stat_col, linha, label_curto),
                                width='stretch', config={"displayModeBar": False})

            if len(ou_data["por_temporada"]) > 1:
                st.markdown('<div class="sec-title"><span class="dot"></span> COMPARATIVO POR TEMPORADA</div>',
                            unsafe_allow_html=True)
                st.plotly_chart(grafico_tendencia_temporadas(ou_data, stat_col, label_curto),
                                width='stretch', config={"displayModeBar": False})

            st.markdown('<div class="sec-title"><span class="dot"></span> ESTATÍSTICAS ADICIONAIS</div>',
                        unsafe_allow_html=True)
            c1, c2, c3, c4, c5 = st.columns(5)
            for cc, lbl, val in [
                (c1, "Máximo",      ou_data["max"]),
                (c2, "Mínimo",      ou_data["min"]),
                (c3, "Desvio Padrão", ou_data["std"]),
                (c4, "Média L5",    ou_data["media_l5"]),
                (c5, "Média L10",   ou_data["media_l10"]),
            ]:
                with cc:
                    st.markdown(f"""
                    <div class="stat-card" style="text-align:center;padding:.8rem;">
                        <div class="sc-label">{lbl}</div>
                        <div class="sc-val" style="font-size:2rem">{val}</div>
                    </div>
                    """, unsafe_allow_html=True)

    # ── TAB 2: HOME · AWAY · REST DAYS ───────────────────
    with tab2:
        if stat_col not in df.columns:
            st.error(f"Coluna {stat_col} não disponível.")
        else:
            render_splits_contextuais(df, stat_col, linha, label_curto)

    # ── TAB 3: MONTE CARLO ───────────────────────────────
    with tab_mc:
        if stat_col not in df.columns:
            st.error(f"Coluna {stat_col} não disponível para simulação.")
        else:
            with st.spinner("🎲 Simulando 10 000 jogos..."):
                mc = simular_monte_carlo(df, stat_col, linha, n_sim=10_000)
            render_monte_carlo(mc, stat_label, linha)

    # ── TAB ODDS AO VIVO ─────────────────────────────────
    with tab_odds:
        st.markdown(
            '<div class="sec-title"><span class="dot"></span>'
            ' ODDS — MODO DEMO / TEMPO REAL</div>',
            unsafe_allow_html=True,
        )

        # Calcula prob histórica para EV
        prob_hist = 50.0
        if stat_col in df.columns:
            total_h = len(df)
            over_h  = int((df[stat_col] > linha).sum())
            prob_hist = round(over_h / total_h * 100, 1) if total_h else 50.0

        if not odds_api_key:
            # ── MODO DEMO ─────────────────────────────────
            st.info(
                "⚡ **Modo Demo ativo** — odds geradas a partir do histórico do jogador. "
                "Para odds reais, insira sua API Key gratuita da "
                "[The Odds API](https://the-odds-api.com) na sidebar (500 req/mês grátis)."
            )
            with st.spinner("⚡ Gerando odds simuladas..."):
                props_demo = gerar_odds_demo(df, stat_col, linha)
            render_odds_card(props_demo, nome, stat_label, linha, prob_hist)
            _render_tabela_conversao()

            # Gráfico comparativo demo
            if props_demo.get("encontrado") and props_demo.get("bookmakers"):
                _render_grafico_odds(props_demo["bookmakers"], linha)

        else:
            # ── MODO REAL ─────────────────────────────────
            with st.spinner("📡 Buscando jogos NBA de hoje..."):
                jogos = buscar_jogos_nba(odds_api_key)

            if isinstance(jogos, dict) and "erro" in jogos:
                st.error("❌ " + jogos["erro"])
                st.info("⚡ Exibindo Modo Demo enquanto isso:")
                props_demo = gerar_odds_demo(df, stat_col, linha)
                render_odds_card(props_demo, nome, stat_label, linha, prob_hist)
            elif not jogos:
                st.info("Nenhum jogo NBA hoje. Exibindo Modo Demo:")
                props_demo = gerar_odds_demo(df, stat_col, linha)
                render_odds_card(props_demo, nome, stat_label, linha, prob_hist)
            else:
                opcoes_jogos = {
                    j.get("away_team", "") + " @ " + j.get("home_team", ""): j.get("id")
                    for j in jogos
                }
                col_sel, col_btn = st.columns([4, 1])
                with col_sel:
                    jogo_sel = st.selectbox("Selecione o jogo", list(opcoes_jogos.keys()))
                with col_btn:
                    if st.button("🔄 Atualizar"):
                        st.cache_data.clear()

                event_id = opcoes_jogos[jogo_sel]
                with st.spinner(f"📡 Buscando props de {nome}..."):
                    props = buscar_props_para_jogo(odds_api_key, event_id, nome, stat_col)

                if "erro" in props:
                    st.warning(props["erro"] + " — exibindo Modo Demo:")
                    props = gerar_odds_demo(df, stat_col, linha)

                render_odds_card(props, nome, stat_label, linha, prob_hist)
                _render_tabela_conversao()
                if props.get("encontrado") and props.get("bookmakers"):
                    _render_grafico_odds(props["bookmakers"], linha)

    # ── TAB ESTILO & MATCHUP ──────────────────────────────
    with tab_estilo:
        st.markdown(
            '<div class="sec-title"><span class="dot"></span>'
            ' ESTILO DE JOGO · MATCHUP · PACE</div>',
            unsafe_allow_html=True,
        )

        col_e1, col_e2 = st.columns([1, 1])
        with col_e1:
            render_estilo_jogador(stats_adv, nome)

            # Stats avançadas
            off_r  = stats_adv.get("off_rating",  "—")
            def_r  = stats_adv.get("def_rating",  "—")
            net_r  = stats_adv.get("net_rating",  "—")
            ast_pct= stats_adv.get("ast_pct",     "—")
            pie    = stats_adv.get("pie",          "—")
            usg_v  = stats_adv.get("usg_adv") or stats_adv.get("usg_pct", "—")

            st.markdown(
                '<div class="sec-title" style="margin-top:.8rem"><span class="dot"></span>'
                ' STATS AVANÇADAS (NBA.com)</div>',
                unsafe_allow_html=True,
            )
            adv_cols = st.columns(3)
            for col_a, lbl, val, cor in [
                (adv_cols[0], "OffRtg",  str(off_r),              "#ff6b35"),
                (adv_cols[1], "DefRtg",  str(def_r),              "#00d4ff"),
                (adv_cols[2], "NetRtg",  str(net_r),              "#00e676"),
            ]:
                with col_a:
                    st.markdown(
                        '<div class="stat-card" style="text-align:center;padding:.7rem;">'
                        '<div class="sc-label">' + lbl + '</div>'
                        '<div class="sc-val" style="font-size:1.8rem;color:' + cor + '">' + str(val) + '</div>'
                        '</div>', unsafe_allow_html=True,
                    )
            adv_cols2 = st.columns(3)
            for col_a, lbl, val, cor in [
                (adv_cols2[0], "USG%",    str(usg_v) + "%", "#f472b6"),
                (adv_cols2[1], "AST%",    str(ast_pct) + "%", "#00e676"),
                (adv_cols2[2], "PIE",     str(pie) + "%",   "#ffd600"),
            ]:
                with col_a:
                    st.markdown(
                        '<div class="stat-card" style="text-align:center;padding:.7rem;">'
                        '<div class="sc-label">' + lbl + '</div>'
                        '<div class="sc-val" style="font-size:1.8rem;color:' + cor + '">' + str(val) + '</div>'
                        '</div>', unsafe_allow_html=True,
                    )

        with col_e2:
            if adversario and vuln_adv:
                render_matchup_vantagem(
                    stats_adv.get("estilo", {}),
                    vuln_adv, pace_adv, nome, adversario,
                )

                # Tabela de vulnerabilidades completa
                st.markdown(
                    '<div class="sec-title" style="margin-top:.8rem"><span class="dot"></span>'
                    ' VULNERABILIDADES DEFENSIVAS — ' + adversario.upper() + '</div>',
                    unsafe_allow_html=True,
                )
                vuln_rows = [
                    ("🎯 Perímetro / 3pts", vuln_adv.get("vuln_3",  "—"), vuln_adv.get("cor_3",  "#5a6478"),
                     str(vuln_adv.get("fg3_pct_conc", "—")) + "% 3P%",
                     str(vuln_adv.get("rank_3", "—")) + "º/" + str(vuln_adv.get("n_teams", 30))),
                    ("⚡ Penetração / FT",  vuln_adv.get("vuln_ft", "—"), vuln_adv.get("cor_ft", "#5a6478"),
                     str(vuln_adv.get("fta_conc", "—")) + " FTA/j",
                     str(vuln_adv.get("rank_ft", "—")) + "º/" + str(vuln_adv.get("n_teams", 30))),
                    ("🎮 Playmakers / AST", vuln_adv.get("vuln_ast","—"), vuln_adv.get("cor_ast","#5a6478"),
                     str(vuln_adv.get("ast_conc", "—")) + " AST/j",
                     str(vuln_adv.get("rank_ast", "—")) + "º/" + str(vuln_adv.get("n_teams", 30))),
                ]
                rows_html = ""
                for tipo, lbl, cor, stat, rank in vuln_rows:
                    rows_html += (
                        '<div class="matchup-row">'
                        + '<div class="matchup-label">' + tipo + '</div>'
                        + '<div><span class="matchup-tag" style="background:' + cor + '20;'
                        + 'border:1px solid ' + cor + '50;color:' + cor + '">' + lbl + '</span></div>'
                        + '<div class="matchup-val" style="font-size:.78rem;color:var(--muted)">'
                        + stat + ' · ' + rank + '</div>'
                        + '</div>'
                    )
                st.markdown(
                    '<div class="matchup-card">' + rows_html + '</div>',
                    unsafe_allow_html=True,
                )

                # Pace do adversário
                if pace_adv:
                    st.markdown(
                        '<div class="sec-title" style="margin-top:.8rem"><span class="dot"></span>'
                        ' RITMO DE JOGO (PACE) — ' + adversario.upper() + '</div>',
                        unsafe_allow_html=True,
                    )
                    pace_v = pace_adv.get("pace",       "—")
                    p_lbl  = pace_adv.get("pace_label", "—")
                    p_cor  = pace_adv.get("pace_cor",   "#ffd600")
                    off_ra = pace_adv.get("off_rating", "—")
                    def_ra = pace_adv.get("def_rating", "—")
                    r_pace = pace_adv.get("rank_pace",  "—")
                    n_p    = pace_adv.get("n_teams",    30)
                    pace_html = (
                        '<div class="pace-row">'
                        + '<div class="pace-stat"><div class="pv" style="color:' + p_cor + '">'
                        + str(pace_v) + '</div><div class="pl">Pace</div></div>'
                        + '<div class="pace-stat"><div class="pv" style="color:var(--muted);font-size:1rem;">'
                        + p_lbl + '</div><div class="pl">Classificação</div></div>'
                        + '<div class="pace-stat"><div class="pv" style="color:#ff6b35">'
                        + str(off_ra) + '</div><div class="pl">OffRtg</div></div>'
                        + '<div class="pace-stat"><div class="pv" style="color:#00d4ff">'
                        + str(def_ra) + '</div><div class="pl">DefRtg</div></div>'
                        + '<div class="pace-stat"><div class="pv" style="color:var(--muted);font-size:1.1rem;">'
                        + str(r_pace) + 'º/' + str(n_p) + '</div><div class="pl">Rank Pace</div></div>'
                        + '</div>'
                    )
                    st.markdown(pace_html, unsafe_allow_html=True)
            else:
                st.markdown(
                    '<div class="estilo-card" style="text-align:center;padding:2.5rem;">'
                    '<div style="font-size:2rem;margin-bottom:.5rem;">🛡️</div>'
                    '<div style="color:var(--muted);font-size:.9rem;">'
                    'Ative <b style="color:var(--text)">Adversário</b> na sidebar<br>'
                    'para ver: matchup de estilo, vulnerabilidades defensivas e Pace.</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )

    # ── TAB ADVERSÁRIO H2H ───────────────────────────────
    with tab3:
        if not adversario:
            st.info("👈 Ative **Analisar contra adversário** na barra lateral (ex: LAL, BOS, GSW, OKC).")
        elif stat_col not in df.columns:
            st.error(f"Coluna {stat_col} não disponível.")
        else:
            # Defesa do adversário no topo
            if defesa_adv:
                st.markdown(
                    '<div class="sec-title"><span class="dot"></span>'
                    ' ANÁLISE DEFENSIVA — ' + adversario.upper() + '</div>',
                    unsafe_allow_html=True,
                )
                c_def1, c_def2 = st.columns([1, 2])
                with c_def1:
                    render_defesa_card(defesa_adv, adversario, h2h_defesa)
                with c_def2:
                    # Gráfico de pts concedidos vs média liga
                    media_liga = 112.5
                    pts_conc   = defesa_adv.get("pts_concedidos", media_liga)
                    rank       = defesa_adv.get("rank_def_pts", 15)
                    n_t        = defesa_adv.get("n_teams", 30)
                    cor_bar    = defesa_adv.get("def_cor", "#ffd600")
                    fig_def = go.Figure()
                    fig_def.add_trace(go.Bar(
                        x=[adversario.upper(), "Média Liga"],
                        y=[pts_conc, media_liga],
                        marker_color=[cor_bar, "rgba(90,100,120,.5)"],
                        text=[str(pts_conc), str(media_liga)],
                        textposition="outside",
                        textfont=dict(size=13, color="#e8edf5"),
                    ))
                    fig_def.add_hline(
                        y=media_liga, line_dash="dot",
                        line_color="rgba(255,255,255,.3)", line_width=1,
                        annotation_text="Média liga",
                        annotation_font_color="#9aa3b2", annotation_font_size=10,
                    )
                    fig_def.update_layout(
                        template="plotly_dark",
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        margin=dict(t=20, b=10, l=0, r=0), height=220,
                        title=dict(
                            text="Pts concedidos/jogo · Ranking " + str(rank) + "º/" + str(n_t),
                            font=dict(size=11, color="#5a6478"), x=0,
                        ),
                        xaxis=dict(showgrid=False),
                        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)",
                                   range=[max(0, pts_conc - 20), pts_conc + 20]),
                        showlegend=False,
                    )
                    st.plotly_chart(fig_def, width='stretch',
                                    config={"displayModeBar": False})

                    if pred_ml and pred_ml.get("_usa_defesa"):
                        ajuste_pts = pred_ml.get("pts", {}).get("ajuste_defesa")
                        if ajuste_pts is not None:
                            cor_aj = "#ff3d57" if ajuste_pts < 0 else "#00e676"
                            sinal  = "▼" if ajuste_pts < 0 else "▲"
                            st.markdown(
                                '<div style="background:rgba(0,0,0,.2);border:1px solid '
                                + cor_aj + '33;border-radius:8px;padding:.6rem 1rem;'
                                'font-size:.82rem;margin-top:.5rem;">'
                                '<span style="color:' + cor_aj + ';font-weight:700;">'
                                + sinal + ' ' + str(abs(ajuste_pts)) + ' pts</span>'
                                ' de ajuste na previsão por causa da defesa de '
                                + adversario.upper() + '.</div>',
                                unsafe_allow_html=True,
                            )
                st.markdown("---")

            st.markdown(f'<div class="sec-title"><span class="dot"></span> H2H vs {adversario}</div>',
                        unsafe_allow_html=True)
            render_adversario_section(df, stat_col, linha, stat_label, label_curto, adversario)

    # ── TAB 5: HISTÓRICO COMPLETO ─────────────────────────
    with tab4:
        st.markdown('<div class="sec-title"><span class="dot"></span> PONTOS</div>',
                    unsafe_allow_html=True)
        st.plotly_chart(grafico_historico(df, "PTS", linha if stat_col == "PTS" else df["PTS"].mean(), "PTS", n_jogos),
                        width='stretch', config={"displayModeBar": False})

        col_r1, col_r2 = st.columns(2)
        with col_r1:
            st.markdown('<div class="sec-title"><span class="dot"></span> REBOTES</div>',
                        unsafe_allow_html=True)
            st.plotly_chart(grafico_historico(df, "REB", linha if stat_col == "REB" else df["REB"].mean(), "REB", n_jogos),
                            width='stretch', config={"displayModeBar": False})
        with col_r2:
            st.markdown('<div class="sec-title"><span class="dot"></span> ASSISTÊNCIAS</div>',
                        unsafe_allow_html=True)
            st.plotly_chart(grafico_historico(df, "AST", linha if stat_col == "AST" else df["AST"].mean(), "AST", n_jogos),
                            width='stretch', config={"displayModeBar": False})

        if "FANTASY_PTS" in df.columns:
            st.markdown('<div class="sec-title"><span class="dot"></span> FANTASY POINTS</div>',
                        unsafe_allow_html=True)
            st.plotly_chart(grafico_historico(df, "FANTASY_PTS",
                                              linha if stat_col == "FANTASY_PTS" else df["FANTASY_PTS"].mean(),
                                              "Fantasy", n_jogos),
                            width='stretch', config={"displayModeBar": False})

    # ── TAB 6: TABELA ─────────────────────────────────────
    with tab5:
        st.markdown('<div class="sec-title"><span class="dot"></span> GAME LOG COMPLETO</div>',
                    unsafe_allow_html=True)

        cols_show = ["GAME_DATE", "SEASON", "MATCHUP", "WL", "MIN",
                     "HOME", "REST_DAYS", "B2B",
                     "PTS", "REB", "AST", "STL", "BLK", "FG_PCT",
                     "FG3_PCT", "FT_PCT", "TS_PCT", "FANTASY_PTS",
                     "OREB", "DREB", "TOV", "PLUS_MINUS"]
        cols_avail = [c for c in cols_show if c in df.columns]
        df_show    = df[cols_avail].sort_values("GAME_DATE", ascending=False).copy()
        df_show["GAME_DATE"] = df_show["GAME_DATE"].dt.strftime("%d/%m/%Y")

        for pct_col in ["FG_PCT", "FG3_PCT", "FT_PCT", "TS_PCT"]:
            if pct_col in df_show.columns:
                df_show[pct_col] = (df_show[pct_col] * 100).round(1).astype(str) + "%"

        if "HOME" in df_show.columns:
            df_show["HOME"] = df_show["HOME"].map({1: "🏠", 0: "✈️"})
        if "B2B" in df_show.columns:
            df_show["B2B"]  = df_show["B2B"].map({1: "✅", 0: ""})

        rename_map = {
            "GAME_DATE": "Data", "SEASON": "Temp.", "MATCHUP": "Jogo",
            "WL": "V/D", "MIN": "Min", "HOME": "Local", "REST_DAYS": "Desc.",
            "B2B": "B2B", "PTS": "Pts", "REB": "Reb", "AST": "Ast",
            "STL": "Roubo", "BLK": "Toco", "FG_PCT": "FG%",
            "FG3_PCT": "3P%", "FT_PCT": "LL%", "TS_PCT": "TS%",
            "FANTASY_PTS": "Fantasy", "OREB": "OR", "DREB": "DR",
            "TOV": "TO", "PLUS_MINUS": "+/-",
        }
        df_show = df_show.rename(columns=rename_map)

        def colorir_wl(val):
            if val == "W": return "background-color:rgba(0,230,118,.15);color:#00e676;font-weight:700"
            if val == "L": return "background-color:rgba(255,61,87,.1);color:#ff3d57;font-weight:700"
            return ""

        def colorir_pts(val):
            try:
                v = float(val)
                if v >= 40: return "color:#ff6b35;font-weight:800"
                if v >= 30: return "color:#ffd600;font-weight:700"
                if v >= 20: return "color:#00d4ff;font-weight:600"
            except Exception:
                pass
            return ""

        styled = (
            df_show.style
            .applymap(colorir_wl, subset=["V/D"] if "V/D" in df_show.columns else [])
            .applymap(colorir_pts, subset=["Pts"] if "Pts" in df_show.columns else [])
            .set_properties(**{
                "background-color": "#0e1219", "color": "#9aa3b2",
                "border": "1px solid rgba(255,255,255,0.05)", "font-size": "0.8rem",
            })
            .set_table_styles([{"selector": "th", "props": [
                ("background-color", "#141922"), ("color", "#5a6478"),
                ("font-size", "0.72rem"), ("letter-spacing", "1.5px"),
                ("text-transform", "uppercase"), ("padding", "0.5rem 0.6rem"),
                ("border", "1px solid rgba(255,255,255,0.05)"),
            ]}])
        )
        st.dataframe(styled, width='stretch', height=500)

        csv = df_show.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Baixar CSV",
            data=csv,
            file_name=f"{nome.replace(' ', '_')}_gamelog.csv",
            mime="text/csv",
        )

    # ── TAB 9: COMPARAÇÃO ────────────────────────────────
    if tab_cmp is not None:
        with tab_cmp:
            if df_comp.empty:
                st.error(f"❌ Sem dados para {jogador_comp_nome} nas temporadas selecionadas.")
            else:
                render_comparacao(df, df_comp, nome, jogador_comp_nome, stat_col, linha)

    # ── Rodapé ───────────────────────────────────────────
    st.markdown("""
    <div style="text-align:center;margin-top:2rem;padding:.8rem;
                color:#2d3748;font-size:.72rem;
                border-top:1px solid rgba(255,255,255,0.04);">
        NBA Analytics PRO v5 · nba_api · RF + XGBoost (10 features) · Estilo de Jogo · Matchup · Pace ·
        Vulnerabilidade Defensiva · Monte Carlo · Odds ao Vivo · EV · Vig · Plotly · Streamlit
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    renderizar_dashboard()