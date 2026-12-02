# gold_pro_v5.py — Gold (XAUUSD) Ultimate Pro Analyzer v5.0
# Streamlit Cloud Ready | No Missing Dependencies | Native Auto-Refresh

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import streamlit.components.v1 as components

st.set_page_config(page_title="Gold Ultimate Pro Analyzer 🥇", page_icon="🥇", layout="wide")

# =========================================================
# NATIVE JAVASCRIPT AUTO-REFRESH (Har 60 second me page reload)
# =========================================================
components.html("""
    <script>
        setTimeout(function(){
            window.location.reload();
        }, 60000);
    </script>
""", height=0)

# =========================================================
# DARK THEME CSS INJECTION
# =========================================================
st.markdown("""
<style>
    .stApp {
        background-color: #0b0f19;
        color: #f3f4f6;
    }
    div.stMetric {
        background-color: #161b22;
        border: 1px solid #30363d;
        padding: 15px;
        border-radius: 12px;
    }
    div.stButton > button {
        background-color: #238636;
        color: white;
        border-radius: 8px;
        border: none;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# =========================================================
# DATA FETCHING (Multi-Fallback)
# =========================================================
@st.cache_data(ttl=25)
def load_data(symbol="GC=F", period="1mo", interval="15m"):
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
# TECHNICAL INDICATORS
# =========================================================
def rsi(s, n=14):
    d = s.diff()
    g = d.clip(lower=0).rolling(n).mean()
    l = (-d.clip(upper=0)).rolling(n).mean()
    return 100 - (100 / (1 + g / l.replace(0, np.nan)))

def atr(df, n=14):
    h, l, c = df["High"], df["Low"], df["Close"]
    tr = pd.concat([h-l, (h-c.shift()).abs(), (l-c.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()

# =========================================================
# ADVANCED ANALYZER LOGIC (Liquidity, Patterns, FVG, OB)
# =========================================================
def swings(df, n=5):
    hi = df["High"].rolling(n*2+1, center=True).max()
    lo = df["Low"].rolling(n*2+1, center=True).min()
    return df["High"][df["High"] == hi].dropna(), df["Low"][df["Low"] == lo].dropna()

def key_levels(df):
    sh, sl = swings(df)
    a = atr(df).iloc[-1]
    res = float(sh.tail(3).max() if len(sh) else df["High"].tail(20).max())
    sup = float(sl.tail(3).min() if len(sl) else df["Low"].tail(20).min())
    return res, sup, float(a)

def candle_patterns(df):
    o, h, l, c = df["Open"].iloc[-1], df["High"].iloc[-1], df["Low"].iloc[-1], df["Close"].iloc[-1]
    po, pc = df["Open"].iloc[-2], df["Close"].iloc[-2]
    body, rng = abs(c - o), (h - l) or 1e-9
    up_wick, dn_wick = h - max(c, o), min(c, o) - l
    out = []
    if body <= rng * 0.1: out.append("Doji (Indecision ⚠️)")
    if dn_wick >= body * 2 and up_wick <= body: out.append("Hammer (Bullish Reversal 🟢)")
    if up_wick >= body * 2 and dn_wick <= body: out.append("Shooting Star (Bearish Reversal 🔴)")
    if c > o and pc < po and c > po and o < pc: out.append("Bullish Engulfing 🟢")
    if c < o and pc > po and c < po and o > pc: out.append("Bearish Engulfing 🔴")
    return out or ["Koi clear candle pattern nahi"]

def chart_pattern(df):
    sh, sl = swings(df)
    if len(sh) < 3 or len(sl) < 3: return "Range Market / Consolidation"
    hh, hl = sh.iloc[-1] > sh.iloc[-3], sl.iloc[-1] > sl.iloc[-3]
    lh, ll = sh.iloc[-1] < sh.iloc[-3], sl.iloc[-1] < sl.iloc[-3]
    if hh and hl: return "Higher High + Higher Low = UPTREND ↗"
    if lh and ll: return "Lower High + Lower Low = DOWNTREND ↘"
    return "Sideways / Choppy Range ↔"

def fvg(df):
    if len(df) < 5: return "Data kam hai"
    h, l = df["High"], df["Low"]
    for i in range(len(df)-2, 1, -1):
        if l.iloc[i-1] > h.iloc[i+1]: return f"Bullish FVG @ ${l.iloc[i-1]:,.2f} 🟢"
        if h.iloc[i-1] < l.iloc[i+1]: return f"Bearish FVG @ ${h.iloc[i-1]:,.2f} 🔴"
    return "Koi FVG nahi"

def order_block(df):
    body = (df["Close"] - df["Open"]).abs()
    for i in range(len(df)-2, max(len(df)-20, 1), -1):
        if body.iloc[i] > body.tail(20).mean() * 1.8:
            bull = df["Close"].iloc[i] > df["Open"].iloc[i]
            z = df.iloc[i-1]
            return f"Bullish OB @ ${z['Low']:,.2f} 🟢" if bull else f"Bearish OB @ ${z['High']:,.2f} 🔴"
    return "Order Block nahi mila"

def liquidity_sweep(df):
    if len(df) < 15: return "Safe / No Sweep"
    recent_high = df["High"].iloc[-15:-2].max()
    recent_low = df["Low"].iloc[-15:-2].min()
    h, l, c = df["High"].iloc[-1], df["Low"].iloc[-1], df["Close"].iloc[-1]
    
    if h > recent_high and c < recent_high:
        return "⚠️ **Buy-Side Liquidity Sweep (Bearish Trap Detected!)** - Smart money ne retail buy stop hunt kiye hain."
    if l < recent_low and c > recent_low:
        return "⚠️ **Sell-Side Liquidity Sweep (Bullish Trap Detected!)** - Smart money ne retail sell stop hunt kiye hain."
    return "✅ Liquidity Safe (No artificial manipulation spotted)"

def trade_setup(price, a):
    return {
        "Long":  {"Entry": price, "SL": price - 1.5 * a, "TP1": price + 1.5 * a, "TP2": price + 3 * a},
        "Short": {"Entry": price, "SL": price + 1.5 * a, "TP1": price - 1.5 * a, "TP2": price - 3 * a},
    }

def lot_size(balance, risk_pct, sl_dollars):
    risk = balance * risk_pct / 100
    lots = risk / (sl_dollars * 100)
    return round(max(lots, 0.0), 2), round(risk, 2)

# =========================================================
# CHART RENDERER
# =========================================================
def render_chart(df):
    d = df.tail(120).reset_index()
    d = d.rename(columns={d.columns[0]: "time"})
    try:
        import altair as alt
        base = alt.Chart(d).encode(x=alt.X("time:T", title="Time"))
        rule = base.mark_rule().encode(alt.Y("Low:Q", title="Price ($)"), alt.Y2("High:Q"))
        bar = base.mark_bar().encode(
            y="Open:Q", y2="Close:Q",
            color=alt.condition(alt.datum.Close > alt.datum.Open, alt.value("#238636"), alt.value("#da3633"))
        )
        ch = alt.layer(rule, bar).properties(height=420, background='#0b0f19')
        st.altair_chart(ch, use_container_width=True)
    except Exception:
        st.line_chart(df["Close"].tail(120))

# =========================================================
# MAIN DASHBOARD APP
# =========================================================
def main():
    st.title("🥇 Gold (XAUUSD) Ultimate Pro Analyzer v5.0")
    st.caption("Smart Money Concept (SMC) | Liquidity Tracking | Multi-TF Trend | Risk Management")

    with st.sidebar:
        st.header("⚙️ Settings & Risk")
        sym = st.selectbox("Market Symbol", ["GC=F", "XAUUSD=X", "GLD"], 0)
        tf_map = {"15 min (Intraday)": "15m", "1 hour (Swing)": "1h", "1 Day (Position)": "1d"}
        tf_label = st.selectbox("Timeframe", list(tf_map), 0)
        interval = tf_map[tf_label]
        period = {"15m": "1mo", "1h": "3mo", "1d": "1y"}[interval]
        
        st.markdown("---")
        st.subheader("💰 Lot & Risk Calculator")
        bal = st.number_input("Account Balance ($)", 50.0, 1_000_000.0, 500.0, 50.0)
        riskp = st.slider("Risk per Trade (%)", 0.5, 5.0, 1.0, 0.5)

    df = load_data(sym, period, interval)
    if df.empty:
        st.error("Data load nahi ho paaya. Network check karein.")
        return

    price = float(df["Close"].iloc[-1])
    res, sup, a = key_levels(df)
    setup = trade_setup(price, a)
    r_val = rsi(df["Close"]).iloc[-1]
    liq_status = liquidity_sweep(df)

    # =========================================================
    # LIVE ALERTS & OVERTRADE WARNING SYSTEM
    # =========================================================
    st.subheader("🚨 Smart Alerts & Decision Center")
    
    col_a, col_b = st.columns(2)
    with col_a:
        if r_val > 70:
            st.warning(f"⚠️ **RSI Overbought ({r_val:.1f})**: Market me pullback ya correction aa sakta hai. Fresh BUY se bachein!")
        elif r_val < 30:
            st.warning(f"⚠️ **RSI Oversold ({r_val:.1f})**: Market oversold hai. Smart recovery ka wait karein.")
        else:
            st.info(f"ℹ️ **RSI Balanced ({r_val:.1f})**: Momentum stable hai.")
            
    with col_b:
        if "Sweep" in liq_status or abs(price - res) < (a * 0.25) or abs(price - sup) < (a * 0.25):
            st.error("🛑 **OVERTRADE WARNING / WAIT**: Price key level ya liquidity zone par hai! Trap ban sakta hai, abhi trade mat lo.")
        else:
            st.success("✅ **Market Safe Zone**: Conditions normal hain, setups explore kar sakte hain.")

    # Key Metrics
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Current Gold Price", f"${price:,.2f}")
    m2.metric("Resistance Level", f"${res:,.2f}")
    m3.metric("Support Level", f"${sup:,.2f}")
    m4.metric("ATR Volatility", f"${a:,.2f}")

    # Trade Setups (SL / TP)
    st.subheader("🎯 Pro Trade Setups (SL, TP1, TP2)")
    c1, c2 = st.columns(2)
    L, S = setup["Long"], setup["Short"]
    
    with c1:
        st.markdown("**🟢 BUY / LONG SETUP**")
        st.write(f"**Entry:** ${L['Entry']:,.2f} | **SL:** ${L['SL']:,.2f}")
        st.write(f"**TP1:** ${L['TP1']:,.2f} | **TP2:** ${L['TP2']:,.2f}")
        lots, rk = lot_size(bal, riskp, L["Entry"] - L["SL"])
        st.caption(f"Recommended Lot Size: `{lots}` lots | Risk Amount: `${rk}`")
        
    with c2:
        st.markdown("**🔴 SELL / SHORT SETUP**")
        st.write(f"**Entry:** ${S['Entry']:,.2f} | **SL:** ${S['SL']:,.2f}")
        st.write(f"**TP1:** ${S['TP1']:,.2f} | **TP2:** ${S['TP2']:,.2f}")
        lots, rk = lot_size(bal, riskp, S["SL"] - S["Entry"])
        st.caption(f"Recommended Lot Size: `{lots}` lots | Risk Amount: `${rk}`")

    # Deep Market Analysis (SMC + Liquidity + Patterns)
    st.subheader("🔍 Advanced Smart Money Analysis")
    
    ac1, ac2 = st.columns(2)
    ac1.write("**Primary Market Trend:** " + chart_pattern(df))
    ac2.write("**Liquidity Analysis:** " + liq_status)
    
    ac3, ac4 = st.columns(2)
    ac3.write("**Order Block (OB):** " + order_block(df))
    ac4.write("**Fair Value Gap (FVG):** " + fvg(df))

    st.subheader("🕯️ Candlestick Price Action")
    st.write(" | ".join(candle_patterns(df)))

    # Chart Display
    st.subheader("📈 Live Moving Price Chart")
    render_chart(df)

    # Footer & Download
    st.download_button("⬇️ Download Raw Analysis CSV", df.tail(200).to_csv().encode(), "gold_pro_data.csv", "text/csv")
    st.caption(f"⚡ Auto-refresh active (Every 60s) | Last Sync: {datetime.now():%H:%M:%S}")

if __name__ == "__main__":
    main()
