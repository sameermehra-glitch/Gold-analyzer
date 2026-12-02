# gold_pro.py — Gold (XAUUSD) Professional Analyzer v3.2
# Streamlit Cloud ready | Hinglish + English | Dark Theme / No TA-Lib

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime

st.set_page_config(page_title="Gold Pro Analyzer 🥇", page_icon="🥇", layout="wide")

# =========================================================
# DARK THEME CSS INJECTION
# =========================================================
st.markdown("""
<style>
    .stApp {
        background-color: #0e1117;
        color: #ffffff;
    }
    div.stMetric {
        background-color: #1a1c24;
        border: 1px solid #30333d;
        padding: 15px;
        border-radius: 10px;
    }
    div.stButton > button {
        background-color: #26a69a;
        color: white;
        border-radius: 8px;
        border: none;
    }
</style>
""", unsafe_allow_html=True)

# =========================================================
# DATA / Data Fetch
# =========================================================
@st.cache_data(ttl=60)
def load_data(symbol="GC=F", period="1mo", interval="15m"):
    """Gold data laata hai. Fail ho to dusra symbol try karta hai."""
    for sym in [symbol, "XAUUSD=X", "GLD"]:
        try:
            df = yf.Ticker(sym).history(period=period, interval=interval)
            if not df.empty:
                df.attrs["symbol"] = sym
                return df
        except Exception:
            continue
    return pd.DataFrame()

# =========================================================
# INDICATORS / Indicators (manual, TA-Lib free)
# =========================================================
def ema(s, n):        return s.ewm(span=n, adjust=False).mean()

def rsi(s, n=14):
    d = s.diff()
    g = d.clip(lower=0).rolling(n).mean()
    l = (-d.clip(upper=0)).rolling(n).mean()
    return 100 - (100 / (1 + g / l.replace(0, np.nan)))

def macd(s, f=12, sl=26, sig=9):
    line = ema(s, f) - ema(s, sl)
    signal = ema(line, sig)
    return line, signal, line - signal

def bollinger(s, n=20, k=2):
    m = s.rolling(n).mean()
    sd = s.rolling(n).std()
    return m + k*sd, m, m - k*sd

def atr(df, n=14):
    h, l, c = df["High"], df["Low"], df["Close"]
    tr = pd.concat([h-l, (h-c.shift()).abs(), (l-c.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()

def stochastic(df, n=14, d=3):
    lo = df["Low"].rolling(n).min()
    hi = df["High"].rolling(n).max()
    k = 100 * (df["Close"] - lo) / (hi - lo)
    return k, k.rolling(d).mean()

def adx(df, n=14):
    up, dn = df["High"].diff(), -df["Low"].diff()
    plus  = np.where((up > dn) & (up > 0), up, 0.0)
    minus = np.where((dn > up) & (dn > 0), dn, 0.0)
    h, l, c = df["High"], df["Low"], df["Close"]
    tr = pd.concat([h-l, (h-c.shift()).abs(), (l-c.shift()).abs()], axis=1).max(axis=1)
    atrn = tr.rolling(n).mean()
    pdi = 100 * pd.Series(plus,  index=df.index).rolling(n).mean() / atrn
    mdi = 100 * pd.Series(minus, index=df.index).rolling(n).mean() / atrn
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.rolling(n).mean(), pdi, mdi

# =========================================================
# LEVELS / Key Levels
# =========================================================
def swings(df, n=5):
    hi = df["High"].rolling(n*2+1, center=True).max()
    lo = df["Low"].rolling(n*2+1, center=True).min()
    sh = df["High"][df["High"] == hi].dropna()
    sl = df["Low"][df["Low"] == lo].dropna()
    return sh, sl

def key_levels(df):
    sh, sl = swings(df)
    a = atr(df).iloc[-1]
    res = sh.tail(3).max() if len(sh) else df["High"].tail(20).max()
    sup = sl.tail(3).min() if len(sl) else df["Low"].tail(20).min()
    return float(res), float(sup), float(a)

def pivots(df):
    p = df.copy()
    p["date"] = pd.to_datetime(p.index).date
    d = p.groupby("date").agg(H=("High","max"), L=("Low","min"), C=("Close","last"))
    if len(d) < 2: return {}
    H, L, C = d["H"].iloc[-2], d["L"].iloc[-2], d["C"].iloc[-2]
    P = (H+L+C)/3
    return {"P":P, "R1":2*P-L, "S1":2*P-H, "R2":P+(H-L), "S2":P-(H-L)}

def fibo(hi, lo):
    d = hi - lo
    return {"0%":hi, "38.2%":hi-.382*d, "50%":hi-.5*d, "61.8%":hi-.618*d, "100%":lo}

def session_levels(df):
    d = df.copy()
    d["t"] = pd.to_datetime(d.index)
    d["h"] = d["t"].dt.hour
    lon = d[(d.h >= 12) & (d.h < 17)]
    ny  = d[(d.h >= 17.5) & (d.h < 24)]
    out = {}
    if not lon.empty: out["London H/L"] = (lon["High"].max(), lon["Low"].min())
    if not ny.empty:  out["NY H/L"]     = (ny["High"].max(),  ny["Low"].min())
    return out

# =========================================================
# PRICE ACTION & PATTERNS
# =========================================================
def candle_patterns(df):
    o,h,l,c = df["Open"].iloc[-1], df["High"].iloc[-1], df["Low"].iloc[-1], df["Close"].iloc[-1]
    po,pc = df["Open"].iloc[-2], df["Close"].iloc[-2]
    body, rng = abs(c-o), (h-l) or 1e-9
    up_wick, dn_wick = h-max(c,o), min(c,o)-l
    out = []
    if body <= rng*0.1: out.append("Doji (Indecision ⚠️)")
    if dn_wick >= body*2 and up_wick <= body: out.append("Hammer (Bullish Reversal 🟢)")
    if up_wick >= body*2 and dn_wick <= body: out.append("Shooting Star (Bearish Reversal 🔴)")
    if c > o and pc < po and c > po and o < pc: out.append("Bullish Engulfing 🟢")
    if c < o and pc > po and c < po and o > pc: out.append("Bearish Engulfing 🔴")
    return out or ["Koi clear candle pattern nahi"]

def chart_pattern(df):
    sh, sl = swings(df)
    if len(sh) < 3 or len(sl) < 3: return "Data kam hai"
    hh, hl = sh.iloc[-1] > sh.iloc[-3], sl.iloc[-1] > sl.iloc[-3]
    lh, ll = sh.iloc[-1] < sh.iloc[-3], sl.iloc[-1] < sl.iloc[-3]
    if hh and hl: return "Higher High + Higher Low = UPTREND ↗"
    if lh and ll: return "Lower High + Lower Low = DOWNTREND ↘"
    return "Range / Sideways"

def market_structure(df):
    sh, sl = swings(df)
    if len(sh) < 2 or len(sl) < 2: return "N/A"
    c = df["Close"].iloc[-1]
    if c > sh.iloc[-2]: return "BOS Upar — Bullish 🟢"
    if c < sl.iloc[-2]: return "BOS Neeche — Bearish 🔴"
    return "Range ke andar"

def fvg(df):
    if len(df) < 5: return "Data kam hai"
    h, l = df["High"], df["Low"]
    for i in range(len(df)-2, 0, -1):
        if l.iloc[i-1] > h.iloc[i+1]:  return f"Bullish FVG @ ${l.iloc[i-1]:,.2f}"
        if h.iloc[i-1] < l.iloc[i+1]:  return f"Bearish FVG @ ${h.iloc[i-1]:,.2f}"
    return "Koi FVG nahi"

def order_block(df):
    body = (df["Close"] - df["Open"]).abs()
    for i in range(len(df)-2, max(len(df)-20, 1), -1):
        if body.iloc[i] > body.tail(20).mean()*2:
            bull = df["Close"].iloc[i] > df["Open"].iloc[i]
            z = df.iloc[i-1]
            return (f"Bullish OB @ ${z['Low']:,.2f} 🟢" if bull else f"Bearish OB @ ${z['High']:,.2f} 🔴")
    return "Order Block nahi mila"

def liquidity_sweep(df, n=10):
    if len(df) <= n: return "Liquidity Safe"
    ph = df["High"].iloc[-(n+1):-1].max(); pl = df["Low"].iloc[-(n+1):-1].min()
    h, l, c = df["High"].iloc[-1], df["Low"].iloc[-1], df["Close"].iloc[-1]
    if h > ph and c < ph: return "⚠️ Buy-side liquidity sweep (Trap)"
    if l < pl and c > pl: return "⚠️ Sell-side liquidity sweep (Trap)"
    return "Liquidity Safe"

def breakout(df):
    sh, sl = swings(df)
    c = df["Close"].iloc[-1]
    if len(sh) >= 3 and c > sh.tail(3).max(): return "🔼 Resistance Break"
    if len(sl) >= 3 and c < sl.tail(3).min(): return "🔽 Support Break"
    return "None"

# =========================================================
# SIGNAL SCORE & SETUP
# =========================================================
def signal_score(df):
    c = df["Close"]
    score, notes = 50, []
    r = rsi(c).iloc[-1]
    score += 10 if r > 55 else -10 if r < 45 else 0
    _, _, hist = macd(c)
    score += 10 if hist.iloc[-1] > 0 else -10
    a, _, _ = adx(df)
    if not np.isnan(a.iloc[-1]):
        score += 8 if a.iloc[-1] > 25 else -5
    return int(max(0, min(100, score))), notes

def trade_setup(price, a):
    return {
        "Long":  {"Entry": price, "SL": price - 1.5*a, "TP1": price + 1.5*a, "TP2": price + 3*a},
        "Short": {"Entry": price, "SL": price + 1.5*a, "TP1": price - 1.5*a, "TP2": price - 3*a},
    }

def lot_size(balance, risk_pct, sl_dollars):
    risk = balance * risk_pct / 100
    lots = risk / (sl_dollars * 100)
    return round(max(lots, 0.0), 2), round(risk, 2)

# =========================================================
# CHART DISPLAY
# =========================================================
def chart(df):
    d = df.tail(120).reset_index()
    d = d.rename(columns={d.columns[0]: "time"})
    try:
        import altair as alt
        base = alt.Chart(d).encode(x=alt.X("time:T", title="Time"))
        rule = base.mark_rule().encode(alt.Y("Low:Q", title="Price"), alt.Y2("High:Q"))
        bar = base.mark_bar().encode(
            y="Open:Q", y2="Close:Q",
            color=alt.condition(alt.datum.Close > alt.datum.Open, alt.value("#26a69a"), alt.value("#ef5350"))
        )
        ch = alt.layer(rule, bar).properties(height=400, background='#0e1117')
        st.altair_chart(ch, use_container_width=True)
    except Exception:
        st.line_chart(df["Close"].tail(120))

# =========================================================
# MAIN APP
# =========================================================
def main():
    st.title("🥇 Gold (XAUUSD) — Pro Analyzer (Dark)")
    st.caption("Professional Setup Analysis & Risk Management Tool")

    with st.sidebar:
        st.header("⚙️ Settings")
        sym = st.selectbox("Symbol", ["GC=F", "XAUUSD=X", "GLD"], 0)
        tf_map = {"15 min":"15m", "1 hour":"1h", "1 Day":"1d"}
        tf_label = st.selectbox("Timeframe", list(tf_map), 0)
        interval = tf_map[tf_label]
        period = {"15m":"1mo", "1h":"3mo", "1d":"1y"}[interval]
        
        st.markdown("---")
        st.subheader("💰 Risk Calculator")
        bal = st.number_input("Account Balance ($)", 100.0, 1_000_000.0, 500.0, 50.0)
        riskp = st.slider("Risk per trade (%)", 0.5, 5.0, 1.0, 0.5)

    df = load_data(sym, period, interval)
    if df.empty:
        st.error("Data load nahi ho paya. Thodi der baad try karein.")
        return

    price = float(df["Close"].iloc[-1])
    res, sup, a = key_levels(df)
    setup = trade_setup(price, a)
    score, _ = signal_score(df)

    # Metrics
    h1, h2, h3 = st.columns(3)
    h1.metric("Current Price", f"${price:,.2f}")
    h2.metric("ATR (Volatility)", f"${a:,.2f}")
    h3.metric("Setup Score", f"{score}/100")

    # Trade Setup
    st.subheader("🎯 Trade Setup (SL / TP)")
    c1, c2 = st.columns(2)
    L, S = setup["Long"], setup["Short"]
    with c1:
        st.markdown("**🟢 BUY / LONG**")
        st.write(f"Entry: ${L['Entry']:,.2f} | SL: ${L['SL']:,.2f}")
        st.write(f"TP1: ${L['TP1']:,.2f} | TP2: ${L['TP2']:,.2f}")
        lots, rk = lot_size(bal, riskp, L["Entry"] - L["SL"])
        st.caption(f"Lot Size: {lots} | Risk: ${rk}")
    with c2:
        st.markdown("**🔴 SELL / SHORT**")
        st.write(f"Entry: ${S['Entry']:,.2f} | SL: ${S['SL']:,.2f}")
        st.write(f"TP1: ${S['TP1']:,.2f} | TP2: ${S['TP2']:,.2f}")
        lots, rk = lot_size(bal, riskp, S["SL"] - S["Entry"])
        st.caption(f"Lot Size: {lots} | Risk: ${rk}")

    # Structure & Patterns
    st.subheader("🏗️ Market Analysis & Patterns")
    col1, col2 = st.columns(2)
    col1.write("**Chart Pattern:** " + chart_pattern(df))
    col2.write("**Structure:** " + market_structure(df))
    
    col3, col4 = st.columns(2)
    col3.write("**Breakout:** " + breakout(df))
    col4.write("**Liquidity:** " + liquidity_sweep(df))

    col5, col6 = st.columns(2)
    col5.write("**Order Block:** " + order_block(df))
    col6.write("**FVG:** " + fvg(df))

    st.subheader("🕯️ Candle Patterns")
    st.write(" | ".join(candle_patterns(df)))

    # Chart
    st.subheader("📈 Price Chart")
    chart(df)

    # Download
    st.download_button("⬇️ Download CSV Data", df.tail(200).to_csv().encode(), "gold_data.csv", "text/csv")
    st.caption(f"Last updated: {datetime.now():%H:%M:%S}")

if __name__ == "__main__":
    main()
