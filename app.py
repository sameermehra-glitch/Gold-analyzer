# gold_app.py — Gold (XAUUSD) Ultimate Pro Analyzer v6.0
# 100% Streamlit Cloud Compatible | No Errors

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import streamlit.components.v1 as components

st.set_page_config(page_title="Gold Ultimate Pro Analyzer 🥇", page_icon="🥇", layout="wide")

# Native Auto-Refresh every 60 seconds
components.html("""
    <script>
        setTimeout(function(){
            window.location.reload();
        }, 60000);
    </script>
""", height=0)

# Dark Theme CSS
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

@st.cache_data(ttl=25)
def load_data(symbol="GC=F", period="1mo", interval="15m"):
    for sym in [symbol, "XAUUSD=X", "GLD"]:
        try:
            df = yf.Ticker(sym).history(period=period, interval=interval)
            if not df.empty:
                return df
        except Exception:
            continue
    return pd.DataFrame()

def rsi(s, n=14):
    d = s.diff()
    g = d.clip(lower=0).rolling(n).mean()
    l = (-d.clip(upper=0)).rolling(n).mean()
    return 100 - (100 / (1 + g / l.replace(0, np.nan)))

def atr(df, n=14):
    h, l, c = df["High"], df["Low"], df["Close"]
    tr = pd.concat([h-l, (h-c.shift()).abs(), (l-c.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()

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
        if l.iloc[i-1] > h.iloc[i+1]: 
            return f"Bullish FVG @ ${l.iloc[i-1]:,.2f} 🟢"
        if h.iloc[i-1] < l.iloc[i+1]: 
            return f"Bearish FVG @ ${h.iloc[i-1]:,.2f} 🔴"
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
        return "⚠️ **Buy-Side Liquidity Sweep (Bearish Trap Detected!)**"
    if l < recent_low and c > recent_low:
        return "⚠️ **Sell-Side Liquidity Sweep (Bullish Trap Detected!)**"
    return "✅ Liquidity Safe (No manipulation)"

def main():
    st.title("🥇 Gold (XAUUSD) Ultimate Pro Analyzer v6.0")
    st.caption("SMC | Liquidity Tracking | Live Signals | Dark Theme")

    with st.sidebar:
        st.header("⚙️ Settings")
        sym = st.selectbox("Symbol", ["GC=F", "XAUUSD=X", "GLD"], 0)
        tf_map = {"15 min": "15m", "1 hour": "1h", "1 Day": "1d"}
        interval = tf_map[st.selectbox("Timeframe", list(tf_map), 0)]
        period = {"15m": "1mo", "1h": "3mo", "1d": "1y"}[interval]
        
        st.markdown("---")
        bal = st.number_input("Account Balance ($)", 50.0, 1_000_000.0, 500.0, 50.0)
        riskp = st.slider("Risk per Trade (%)", 0.5, 5.0, 1.0, 0.5)

    df = load_data(sym, period, interval)
    if df.empty:
        st.error("Data load nahi ho paaya.")
        return

    price = float(df["Close"].iloc[-1])
    res, sup, a = key_levels(df)
    r_val = rsi(df["Close"]).iloc[-1]
    liq_status = liquidity_sweep(df)

    st.subheader("🚨 Smart Alerts & Decision Center")
    col_a, col_b = st.columns(2)
    with col_a:
        if r_val > 70: st.warning(f"⚠️ **RSI Overbought ({r_val:.1f})**: Avoid fresh BUY!")
        elif r_val < 30: st.warning(f"⚠️ **RSI Oversold ({r_val:.1f})**: Avoid fresh SELL!")
        else: st.info(f"ℹ️ **RSI Stable ({r_val:.1f})**")
    with col_b:
        if "Sweep" in liq_status or abs(price - res) < (a * 0.25):
            st.error("🛑 **WARNING**: Market at Key Zone / Trap! Trade carefully.")
        else:
            st.success("✅ **Market Safe Zone**")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Current Price", f"${price:,.2f}")
    m2.metric("Resistance", f"${res:,.2f}")
    m3.metric("Support", f"${sup:,.2f}")
    m4.metric("ATR Volatility", f"${a:,.2f}")

    st.subheader("🔍 Advanced SMC Analysis")
    ac1, ac2 = st.columns(2)
    ac1.write("**Trend:** " + chart_pattern(df))
    ac2.write("**Liquidity:** " + liq_status)
    
    ac3, ac4 = st.columns(2)
    ac3.write("**Order Block:** " + order_block(df))
    ac4.write("**FVG:** " + fvg(df))

    st.subheader("🕯️ Candlestick Pattern")
    st.write(" | ".join(candle_patterns(df)))

    st.subheader("📈 Live Price Chart")
    try:
        import altair as alt
        d = df.tail(120).reset_index()
        d = d.rename(columns={d.columns[0]: "time"})
        base = alt.Chart(d).encode(x=alt.X("time:T", title="Time"))
        rule = base.mark_rule().encode(alt.Y("Low:Q", title="Price"), alt.Y2("High:Q"))
        bar = base.mark_bar().encode(y="Open:Q", y2="Close:Q", color=alt.condition(alt.datum.Close > alt.datum.Open, alt.value("#238636"), alt.value("#da3633")))
        st.altair_chart(alt.layer(rule, bar).properties(height=400, background='#0b0f19'), use_container_width=True)
    except Exception:
        st.line_chart(df["Close"].tail(120))

    st.caption(f"⚡ Auto-refresh active | Last Sync: {datetime.now():%H:%M:%S}")

if __name__ == "__main__":
    main()
