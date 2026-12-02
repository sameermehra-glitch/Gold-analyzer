# gold_pro.py — Gold (XAUUSD) Professional Analyzer v3
# Streamlit Cloud ready | Hinglish + English | No TA-Lib

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import time
from datetime import datetime, timedelta

st.set_page_config(page_title="Gold Pro Analyzer 🥇", page_icon="🥇", layout="wide")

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
    """Trend strength / Trend ki taakat."""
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
    """Swing high aur swing low / Chart ke peaks."""
    hi = df["High"].rolling(n*2+1, center=True).max()
    lo = df["Low"].rolling(n*2+1, center=True).min()
    sh = df["High"][df["High"] == hi].dropna()
    sl = df["Low"][df["Low"] == lo].dropna()
    return sh, sl

def key_levels(df):
    """Swing + ATR base support resistance / Support & Resistance."""
    sh, sl = swings(df)
    a = atr(df).iloc[-1]
    res = sh.tail(3).max() if len(sh) else df["High"].tail(20).max()
    sup = sl.tail(3).min() if len(sl) else df["Low"].tail(20).min()
    return float(res), float(sup), float(a)

def pivots(df):
    """Classic pivot points / Din ke pivot levels."""
    p = df.copy()
    p["date"] = pd.to_datetime(p.index).date
    d = p.groupby("date").agg(H=("High","max"), L=("Low","min"), C=("Close","last"))
    if len(d) < 2: return {}
    H, L, C = d["H"].iloc[-2], d["L"].iloc[-2], d["C"].iloc[-2]
    P = (H+L+C)/3
    return {"P":P, "R1":2*P-L, "S1":2*P-H, "R2":P+(H-L), "S2":P-(H-L),
            "R3":H+2*(P-L), "S3":L-2*(H-P)}

def fibo(hi, lo):
    d = hi - lo
    return {"0%":hi, "23.6%":hi-.236*d, "38.2%":hi-.382*d, "50%":hi-.5*d,
            "61.8%":hi-.618*d, "79%":hi-.79*d, "100%":lo}

def session_levels(df):
    """London / New York session high-low / Sesh ke levels."""
    d = df.copy()
    d["t"] = pd.to_datetime(d.index)
    d["h"] = d["t"].dt.hour
    lon = d[(d.h >= 12) & (d.h < 17)]   # IST ~ London
    ny  = d[(d.h >= 17.5) & (d.h < 24)] # IST ~ New York
    out = {}
    if not lon.empty: out["London High/Low"] = (lon["High"].max(), lon["Low"].min())
    if not ny.empty:  out["NY High/Low"]     = (ny["High"].max(),  ny["Low"].min())
    return out

# =========================================================
# PRICE ACTION / Price Action Patterns
# =========================================================
def candle_patterns(df):
    """Doji, Hammer, Shooting Star, Engulfing / Candle patterns."""
    o,h,l,c = df["Open"].iloc[-1], df["High"].iloc[-1], df["Low"].iloc[-1], df["Close"].iloc[-1]
    po,pc = df["Open"].iloc[-2], df["Close"].iloc[-2]
    body, rng = abs(c-o), (h-l) or 1e-9
    up_wick, dn_wick = h-max(c,o), min(c,o)-l
    out = []
    if body <= rng*0.1: out.append("Doji (Indecision / Market confused)")
    if dn_wick >= body*2 and up_wick <= body: out.append("Hammer (Bullish reversal 🟢)")
    if up_wick >= body*2 and dn_wick <= body: out.append("Shooting Star (Bearish reversal 🔴)")
    if c > o and pc < po and c > po and o < pc: out.append("Bullish Engulfing 🟢")
    if c < o and pc > po and c < po and o > pc: out.append("Bearish Engulfing 🔴")
    return out or ["Koi clear candle pattern nahi"]

def chart_pattern(df):
    sh, sl = swings(df)
    if len(sh) < 3 or len(sl) < 3: return "Data kam hai / Not enough data"
    hh = sh.iloc[-1] > sh.iloc[-3]; hl = sl.iloc[-1] > sl.iloc[-3]
    lh = sh.iloc[-1] < sh.iloc[-3]; ll = sl.iloc[-1] < sl.iloc[-3]
    if hh and hl: return "Higher High + Higher Low = UPTREND ↗"
    if lh and ll: return "Lower High + Lower Low = DOWNTREND ↘"
    if hh and ll: return "Ascending Triangle (Bullish bias) 🔺"
    if lh and hl: return "Descending Triangle (Bearish bias) 🔻"
    r = sh.tail(3).max() - sh.tail(3).min(); s = sl.tail(3).max() - sl.tail(3).min()
    if abs(r) < atr(df).iloc[-1] and abs(s) < atr(df).iloc[-1]:
        return "Range / Sideways — breakout ka wait karo"
    return "No Clear Pattern / Chart saaf nahi"

def market_structure(df, n=5):
    """BOS / CHoCH / Market structure shift."""
    sh, sl = swings(df, n)
    if len(sh) < 2 or len(sl) < 2: return "N/A"
    c = df["Close"].iloc[-1]
    if c > sh.iloc[-2]: return "BOS upar — Bullish structure break 🟢"
    if c < sl.iloc[-2]: return "BOS neeche — Bearish structure break 🔴"
    if c < sh.iloc[-2] and c > sl.iloc[-2]: return "CHoCH possible — trend change ho sakta hai ⚠️"
    return "Structure clean / Range ke andar"

def fvg(df):
    """Fair Value Gap (3 candle imbalance) / Price ka gap."""
    h, l = df["High"], df["Low"]
    for i in range(len(df)-1, max(len(df)-15, 1), -1):
        if l.iloc[i-1] > h.iloc[i+1]:  return f"Bullish FVG @ ${l.iloc[i-1]:,.2f} (dip buy zone)"
        if h.iloc[i-1] < l.iloc[i+1]:  return f"Bearish FVG @ ${h.iloc[i-1]:,.2f} (rally sell zone)"
    return "Koi FVG nahi / Gap nahi hai"

def order_block(df):
    """Last opposite candle before big move / Institutional zone."""
    body = (df["Close"] - df["Open"]).abs()
    for i in range(len(df)-2, max(len(df)-20, 1), -1):
        if body.iloc[i] > body.tail(20).mean()*2:
            if body.iloc[i-1] == 0: continue
            bull = df["Close"].iloc[i] > df["Open"].iloc[i]
            z = df.iloc[i-1]
            return (f"Bullish OB @ ${z['Low']:,.2f}–${z['High']:,.2f} 🟢" if bull
                    else f"Bearish OB @ ${z['Low']:,.2f}–${z['High']:,.2f} 🔴")
    return "Clear Order Block nahi mila"

def liquidity_sweep(df, n=10):
    """Liquidity grab / Stop hunt detect."""
    ph = df["High"].iloc[-(n+1):-1].max(); pl = df["Low"].iloc[-(n+1):-1].min()
    h, l, c = df["High"].iloc[-1], df["Low"].iloc[-1], df["Close"].iloc[-1]
    if h > ph and c < ph: return "⚠️ Buy-side liquidity sweep — upar trap, neeche ja sakta hai"
    if l < pl and c > pl: return "⚠️ Sell-side liquidity sweep — neeche trap, upar ja sakta hai"
    return "Koi sweep nahi / Liquidity safe"

def breakout(df):
    """Breakout / Rejection detect."""
    sh, sl = swings(df)
    c = df["Close"].iloc[-1]
    if c > sh.tail(3).max(): return "🔼 Resistance break — momentum buy"
    if c < sl.tail(3).min(): return "🔽 Support break — momentum sell"
    return "None / Range ke andar price"

# =========================================================
# SIGNAL SCORE / Trade ki quality (accuracy nahi, score hai)
# =========================================================
def signal_score(df):
    """0-100 score. Jitna zyada, utni strong setup. (Guarantee nahi hai)"""
    c = df["Close"]
    score, notes = 50, []
    r = rsi(c).iloc[-1]
    score += 10 if r > 55 else -10 if r < 45 else 0
    notes.append(f"RSI {r:.0f}")
    _,_,hist = macd(c)
    score += 10 if hist.iloc[-1] > 0 else -10
    notes.append("MACD " + ("bull" if hist.iloc[-1] > 0 else "bear"))
    s50, s200 = c.rolling(50).mean().iloc[-1], c.rolling(200).mean().iloc[-1]
    if not np.isnan(s200):
        score += 12 if c.iloc[-1] > s50 > s200 else -12 if c.iloc[-1] < s50 < s200 else 0
        notes.append("SMA 50/200 aligned" if (c.iloc[-1] > s50 > s200 or c.iloc[-1] < s50 < s200) else "SMA mixed")
    a, pdi, mdi = adx(df)
    if not np.isnan(a.iloc[-1]):
        score += 8 if a.iloc[-1] > 25 else -5
        notes.append(f"ADX {a.iloc[-1]:.0f} " + ("trending" if a.iloc[-1] > 25 else "flat"))
    k, d = stochastic(df)
    score += 6 if k.iloc[-1] > d.iloc[-1] else -6
    notes.append("Stoch " + ("bull cross" if k.iloc[-1] > d.iloc[-1] else "bear cross"))
    bu, bm, bl = bollinger(c)
    if c.iloc[-1] > bu.iloc[-1]: notes.append("BB upper ke bahar (overbought)")
    elif c.iloc[-1] < bl.iloc[-1]: notes.append("BB lower ke bahar (oversold)")
    return int(max(0, min(100, score))), notes

def trade_setup(price, a):
    """ATR based SL/TP — pehle wala ulta isliye tha."""
    return {
        "Long":  {"Entry": price,       "SL": price - 1.5*a, "TP1": price + 1.5*a, "TP2": price + 3*a},
        "Short": {"Entry": price,       "SL": price + 1.5*a, "TP1": price - 1.5*a, "TP2": price - 3*a},
    }

def lot_size(balance, risk_pct, sl_dollars):
    """Kitna lot? (Gold: 1 lot = 100 oz)"""
    risk = balance * risk_pct / 100
    lots = risk / (sl_dollars * 100)
    return round(max(lots, 0.0), 2), round(risk, 2)

# =========================================================
# CHART / Chart (altair, fallback line)
# =========================================================
def chart(df, overlays):
    d = df.tail(120).reset_index()
    d = d.rename(columns={d.columns[0]: "time"})
    try:
        import altair as alt
        base = alt.Chart(d).encode(x=alt.X("time:T", title="Time / Samay"))
        rule = base.mark_rule().encode(alt.Y("Low:Q"), alt.Y2("High:Q"), tooltip=["time:T","Open:Q","High:Q","Low:Q","Close:Q"])
        bar = base.mark_bar().encode(
            y="Open:Q", y2="Close:Q",
            color=alt.condition(alt.datum.Close > alt.datum.Open, alt.value("#26a69a"), alt.value("#ef5350")))
        lines = [base.mark_line(color="#ff9800", strokeWidth=1.5).encode(y=f"{k}:Q") for k in overlays if k in d]
        ch = (rule + bar + *lines).properties(height=420)
        st.altair_chart(ch, use_container_width=True)
    except Exception:
        st.line_chart(df[list(overlays.keys()) + ["Close"]].tail(120))
        st.caption("Candlestick ke liye altair chahiye — line chart dikha rahe hain.")

# =========================================================
# NEWS / News
# =========================================================
def news_block():
    try:
        items = yf.Ticker("GC=F").news or []
    except Exception:
        items = []
    if not items:
        st.caption("News fetch nahi hua. High-impact event (CPI/NFP/Fed) se pehle trade avoid karo.")
        return
    for it in items[:5]:
        t = it.get("title", "")
        link = it.get("link", "")
        st.write(f"- [{t}]({link})" if link else f"- {t}")

# =========================================================
# MAIN / App
# =========================================================
def main():
    st.title("🥇 Gold (XAUUSD) — Professional Analyzer")
    st.caption("Sab analysis technical hai — 100% accuracy / guaranteed profit ka koi indicator nahi hota.")

    with st.sidebar:
        st.header("⚙️ Settings")
        sym = st.selectbox("Symbol / Pair", ["GC=F", "XAUUSD=X", "GLD"], 0)
        tf_map = {"15 min":"15m", "1 hour":"1h", "1 Day":"1d"}
        tf_label = st.selectbox("Timeframe", list(tf_map), 0)
        per_map = {"15m":"1mo", "1h":"3mo", "1d":"1y"}
        interval = tf_map[tf_label]
        period = per_map[interval]
        auto = st.checkbox("Auto-Refresh (60 sec) / Auto refresh", False)
        st.markdown("### 💰 Risk Calculator")
        bal = st.number_input("Account Balance ($)", 100.0, 1_000_000.0, 500.0, 50.0)
        riskp = st.slider("Risk per trade (%)", 0.5, 5.0, 1.0, 0.5)
        st.markdown("---")
        st.caption("Educational tool. Apne risk pe trade karo.")

    df = load_data(sym, period, interval)
    if df.empty:
        st.error("Data nahi mila / No data. Symbol badlo ya thodi der baad try karo.")
        return

    price = float(df["Close"].iloc[-1])
    res, sup, a = key_levels(df)
    setup = trade_setup(price, a)
    score, notes = signal_score(df)

    # ---- Header ----
    h1, h2, h3, h4 = st.columns(4)
    h1.metric("Current Price / Bhav", f"${price:,.2f}")
    h2.metric("ATR (Volatility)", f"${a:,.2f}")
    sc_col = "#26a69a" if score >= 60 else "#ef5350" if score <= 40 else "#ff9800"
    h3.metric("Setup Score /100", f"{score}",
              "Strong 🟢" if score >= 60 else "Weak 🔴" if score <= 40 else "Average 🟡")
    h4.metric("Symbol used", df.attrs.get("symbol", sym))

    # ---- Trade Setup ----
    st.subheader("🎯 Trade Setup — SL / TP (ATR based)")
    L, S = setup["Long"], setup["Short"]
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**🟢 BUY / LONG**")
        st.write(f"Entry: ${L['Entry']:,.2f}")
        st.write(f"Stop Loss: ${L['SL']:,.2f}")
        st.write(f"TP1 (1:1): ${L['TP1']:,.2f}   |   TP2 (1:2): ${L['TP2']:,.2f}")
        lots, rk = lot_size(bal, riskp, L["Entry"] - L["SL"])
        st.caption(f"Lots: {lots} | Risk: ${rk}")
    with c2:
        st.markdown("**🔴 SELL / SHORT**")
        st.write(f"Entry: ${S['Entry']:,.2f}")
        st.write(f"Stop Loss: ${S['SL']:,.2f}")
        st.write(f"TP1 (1:1): ${S['TP1']:,.2f}   |   TP2 (1:2): ${S['TP2']:,.2f}")
        lots, rk = lot_size(bal, riskp, S["SL"] - S["Entry"])
        st.caption(f"Lots: {lots} | Risk: ${rk}")

    # ---- Structure ----
    st.subheader("🏗️ Market Structure / Chart ka structure")
    a1, a2 = st.columns(2)
    a1.write("**Pattern:** " + chart_pattern(df))
    a2.write("**Structure:** " + market_structure(df))
    a3, a4 = st.columns(2)
    a3.write("**Breakout:** " + breakout(df))
    a4.write("**Liquidity:** " + liquidity_sweep(df))
    a5, a6 = st.columns(2)
    a5.write("**Order Block:** " + order_block(df))
    a6.write("**FVG:** " + fvg(df))

    # ---- Candles ----
    st.subheader("🕯️ Candle Patterns")
    st.write(" | ".join(candle_patterns(df)))

    # ---- Levels ----
    st.subheader("📊 Key Levels / Important Levels")
    l1, l2, l3 = st.columns(3)
    with l1:
        st.markdown(f"**Resistance:** ${res:,.2f}")
        st.markdown(f"**Support:** ${sup:,.2f}")
        pv = pivots(df)
        for k, v in pv.items():
            st.write(f"{k}: ${v:,.2f}")
    with l2:
        st.markdown("**Fibonacci**")
        for k, v in fibo(res, sup).items():
            st.write(f"{k}: ${v:,.2f}")
    with l3:
        st.markdown("**Session High/Low**")
        for k, (hi, lo) in session_levels(df).items():
            st.write(f"{k}: ${hi:,.2f} / ${lo:,.2f}")
        if not session_levels(df): st.write("Session data nahi mila")

    # ---- Indicators ----
    st.subheader("📈 Indicators / Indicators ki haalat")
    r = rsi(df["Close"]).iloc[-1]
    ml, sl_, hi_ = macd(df["Close"])
    bu, bm, bl = bollinger(df["Close"])
    k, d = stochastic(df)
    adxv, pdi, mdi = adx(df)
    s50 = df["Close"].rolling(50).mean().iloc[-1]
    s200 = df["Close"].rolling(200).mean().iloc[-1]

    b1, b2, b3, b4 = st.columns(4)
    b1.metric("RSI (14)", f"{r:.1f}", "Overbought 🔴" if r > 70 else "Oversold 🟢" if r < 30 else "Neutral")
    b2.metric("MACD Hist", f"{hi_.iloc[-1]:.3f}", "Bullish 🟢" if hi_.iloc[-1] > 0 else "Bearish 🔴")
    b3.metric("Stoch %K/%D", f"{k.iloc[-1]:.0f}/{d.iloc[-1]:.0f}")
    b4.metric("ADX (Trend)", f"{adxv.iloc[-1]:.0f}" if not np.isnan(adxv.iloc[-1]) else "N/A",
              "Trending" if adxv.iloc[-1] > 25 else "Sideways")
    st.write(f"**Bollinger:** Upper ${bu.iloc[-1]:,.2f} | Mid ${bm.iloc[-1]:,.2f} | Lower ${bl.iloc[-1]:,.2f}")
    st.write(f"**SMA 50:** ${s50:,.2f} | **SMA 200:** " +
             (f"${s200:,.2f}" if not np.isnan(s200) else "N/A (data kam)"))
    st.write(f"**DI:** +DI {pdi.iloc[-1]:.0f} / -DI {mdi.iloc[-1]:.0f}")
    st.write("**Score ke reasons:** " + ", ".join(notes))

    # ---- Multi timeframe ----
    st.subheader("🧭 Multi-Timeframe Trend / Bade frame ka trend")
    mt = {}
    for lbl, iv, pd_ in [("15m","15m","1mo"), ("1H","1h","3mo"), ("1D","1d","1y")]:
        d2 = load_data(sym, pd_, iv)
        if not d2.empty:
            e50, e200 = ema(d2["Close"],50).iloc[-1], ema(d2["Close"],200).iloc[-1]
            mt[lbl] = "UP ↗" if d2["Close"].iloc[-1] > e50 > e200 else \
                      "DOWN ↘" if d2["Close"].iloc[-1] < e50 < e200 else "MIXED"
    for i, (k2, v2) in enumerate(mt.items()):
        st.columns(3)[i % 3].markdown(f"**{k2}:** {v2}")

    # ---- Chart ----
    st.subheader("🕯️ Live Chart / Chart")
    dd = df.copy()
    dd["SMA50"] = ema(dd["Close"], 50)
    dd["BB_Up"], dd["BB_Mid"], dd["BB_Low"] = bollinger(dd["Close"])
    chart(dd, {"SMA50":"SMA50", "BB_Up":"BB_Up", "BB_Low":"BB_Low"})

    # ---- Alerts ----
    st.subheader("🔔 Alerts / Chetaavni")
    al = []
    if r > 70: al.append("⚠️ RSI overbought — buy chase mat karo")
    if r < 30: al.append("⚠️ RSI oversold — sell chase mat karo")
    if a > price * 0.01: al.append("⚠️ Volatility high — SL zyada door rakho")
    if al: [st.warning(x) for x in al]
    else: st.success("Koi major alert nahi / All clear")

    # ---- News ----
    st.subheader("📰 News / Khabrein")
    news_block()

    # ---- Download ----
    st.download_button("⬇️ Data Download (CSV)", df.tail(500).to_csv().encode(), "gold_data.csv", "text/csv")

    st.caption(f"Last updated: {datetime.now():%d-%b-%Y %H:%M:%S} | Educational use only")

    if auto:
        st.info("🔄 60 sec me refresh hoga...")
        time.sleep(60)
        st.rerun()

main()
