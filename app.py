import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import datetime

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="XAUUSD Institutional Pro Analyzer",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- DARK PROFESSIONAL CSS ---
st.markdown("""
    <style>
    .main { background-color: #0e1117; color: #ffffff; }
    .stMetric { background-color: #161b22; padding: 15px; border-radius: 10px; border: 1px solid #30363d; }
    .stAlert { background-color: #1f242d; color: #ffffff; border-radius: 8px; }
    h1, h2, h3 { color: #58a6ff; }
    .pro-box { background: linear-gradient(135deg, #1f4068 0%, #162447 100%); padding: 20px; border-radius: 12px; border: 1px solid #e43f5a; }
    .signal-buy { background-color: #238636; color: white; padding: 10px; border-radius: 6px; text-align: center; font-weight: bold; }
    .signal-sell { background-color: #da3633; color: white; padding: 10px; border-radius: 6px; text-align: center; font-weight: bold; }
    .signal-wait { background-color: #9e6a03; color: white; padding: 10px; border-radius: 6px; text-align: center; font-weight: bold; }
    </style>
""", unsafe_allow_html=True)

# --- HEADER ---
st.title("⚡ XAUUSD INSTITUTIONAL PRO ANALYZER")
st.markdown("🔥 **Hinglish Pro Terminal:** Smart Money Concepts, Order Blocks, Liquidity Sweeps, & Multi-Timeframe Confluence.")

# --- SIDEBAR CONTROLS ---
st.sidebar.header("⚙️ Terminal Settings")
timeframe = st.sidebar.selectbox("Select Timeframe", ["1m", "5m", "15m", "1h", "1d"], index=2)
auto_refresh = st.sidebar.checkbox("🔄 Auto-Refresh Data", value=True)

if auto_refresh:
    st.sidebar.info("💡 Auto-refresh active. Data live sync ho raha hai.")

# --- DATA FETCHER ---
@st.cache_data(ttl=10)
def load_data(tf):
    ticker = "GC=F" # Gold Futures
    period_map = {"1m": "1d", "5m": "5d", "15m": "5d", "1h": "1mo", "1d": "6mo"}
    interval_map = {"1m": "1m", "5m": "5m", "15m": "15m", "1h": "1h", "1d": "1d"}
    
    try:
        df = yf.download(ticker, period=period_map.get(tf, "5d"), interval=interval_map.get(tf, "15m"), progress=False)
        if df.empty:
            # Fallback to alternative ticker if GC=F fails
            df = yf.download("XAU-USD", period="5d", interval="15m", progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df
    except Exception as e:
        return pd.DataFrame()

df = load_data(timeframe)

if df.empty or len(df) < 20:
    st.error("⚠️ Live data fetch karne me error aa raha hai ya market band hai. Thodi der baad try karein!")
else:
    # --- TECHNICAL CALCULATIONS ---
    close = df['Close']
    high = df['High']
    low = df['Low']
    volume = df['Volume'] if 'Volume' in df.columns else pd.Series([100]*len(close))

    current_price = float(close.iloc[-1])
    prev_price = float(close.iloc[-2])
    price_change = current_price - prev_price
    pct_change = (price_change / prev_price) * 100

    # Moving Averages
    sma_50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else current_price
    sma_200 = close.rolling(200).mean().iloc[-1] if len(close) >= 200 else current_price

    # RSI Calculation
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    rsi = float(100 - (100 / (1 + rs))).iloc[-1] if len(rs) > 0 else 50.0

    # ATR (Average True Range) for volatility & SL/TP
    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1]) if len(tr) >= 14 else (current_price * 0.005)

    # Support & Resistance (Institutional Pivot Zones)
    resistance = float(high.tail(20).max())
    support = float(low.tail(20).min())

    # --- ADVANCED SM, FVG & LIQUIDITY SWEEP ---
    def check_liquidity_sweep(d):
        if len(d) < 10: return "No Sweep Detected"
        recent_high = d['High'].iloc[-10:-2].max()
        recent_low = d['Low'].iloc[-10:-2].min()
        curr_h = d['High'].iloc[-1]
        curr_l = d['Low'].iloc[-1]
        
        if curr_h > recent_high and d['Close'].iloc[-1] < recent_high:
            return "🚨 Bearish Liquidity Sweep (Trap for Buyers!)"
        elif curr_l < recent_low and d['Close'].iloc[-1] > recent_low:
            return "🚀 Bullish Liquidity Sweep / Stop Hunt (Smart Money Buy Zone!)"
        return "Stable Market Structure (No Sweep)"

    def check_fvg(d):
        if len(d) < 3: return "None"
        h1, l3 = d['High'].iloc[-3], d['Low'].iloc[-1]
        l1, h3 = d['Low'].iloc[-3], d['High'].iloc[-1]
        if l3 > h1: return f"🟢 Bullish FVG Zone @ ${h1:.2f} - ${l3:.2f}"
        if h3 < l1: return f"🔴 Bearish FVG Zone @ ${h3:.2f} - ${l1:.2f}"
        return "No FVG (Fair Value Gap)"

    liquidity_status = check_liquidity_sweep(df)
    fvg_status = check_fvg(df)

    # --- TOP DASHBOARD METRICS ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("💰 Current Gold (XAUUSD)", f"${current_price:,.2f}", f"{pct_change:+.2f}%")
    col2.metric("📊 RSI (14)", f"{rsi:.1f}", "Overbought > 70 | Oversold < 30" if rsi > 70 or rsi < 30 else "Neutral Zone")
    col3.metric("🛡️ Support Level", f"${support:,.2f}", "Strong Buyer Area")
    col4.metric("⚔️ Resistance Level", f"${resistance:,.2f}", "Strong Seller Area")

    st.markdown("---")

    # --- PRO CHART & TECHNICALS ---
    st.subheader("📈 Live Price Action & Trend Visualizer")
    chart_data = pd.DataFrame({
        'Price': close.tail(100),
        'SMA 50': close.rolling(50).mean().tail(100)
    })
    st.line_chart(chart_data, color=["#58a6ff", "#f85149"])

    # --- ADVANCED TRADE SETUP & RISK MANAGEMENT ---
    st.markdown("---")
    st.subheader("🎯 Institutional Trade Setup & Risk Calculator (SL / TP)")

    t_col1, t_col2, t_col3 = st.columns(3)

    # Logic for Pro Signal
    signal = "WAIT / NO TRADE"
    signal_class = "signal-wait"
    
    if rsi < 40 and current_price <= (support + (atr * 0.5)):
        signal = "🚀 STRONG BUY (Institutional Reversal Zone)"
        signal_class = "signal-buy"
    elif rsi > 60 and current_price >= (resistance - (atr * 0.5)):
        signal = "📉 STRONG SELL (Institutional Rejection Zone)"
        signal_class = "signal-sell"
    elif "Bullish Liquidity Sweep" in liquidity_status:
        signal = "🚀 BUY ON SWEEP (Stop Hunt Reversal)"
        signal_class = "signal-buy"
    elif "Bearish Liquidity Sweep" in liquidity_status:
        signal = "📉 SELL ON SWEEP (Trap Rejection)"
        signal_class = "signal-sell"

    with t_col1:
        st.markdown(f"**AI Trade Signal:**\n<div class='{signal_class}'>{signal}</div>", unsafe_allow_html=True)
        st.write(f"**Market Volatility (ATR):** `${atr:.2f}`")

    with t_col2:
        st.markdown("#### 🛡️ Recommended Risk Setup")
        if "BUY" in signal:
            entry = current_price
            sl = current_price - (atr * 1.5)
            tp1 = current_price + (atr * 1.5)
            tp2 = current_price + (atr * 3.0)
            st.success(f"**Entry:** ~${entry:,.2f}\n\n**Stop Loss (SL):** ${sl:,.2f}\n\n**Target 1 (TP1):** ${tp1:,.2f}\n\n**Target 2 (TP2):** ${tp2:,.2f}")
        elif "SELL" in signal:
            entry = current_price
            sl = current_price + (atr * 1.5)
            tp1 = current_price - (atr * 1.5)
            tp2 = current_price - (atr * 3.0)
            st.error(f"**Entry:** ~${entry:,.2f}\n\n**Stop Loss (SL):** ${sl:,.2f}\n\n**Target 1 (TP1):** ${tp1:,.2f}\n\n**Target 2 (TP2):** ${tp2:,.2f}")
        else:
            st.warning("⚠️ Market sideways hai. Koi clear setup nahi hai. **Wait karo, overtrade mat karo!**")

    with t_col3:
        st.markdown("#### 🧠 Smart Money & Liquidity Analysis")
        st.write(f"**Liquidity Status:** {liquidity_status}")
        st.write(f"**Fair Value Gap (FVG):** {fvg_status}")
        st.info("💡 **Pro Tip:** Jab tak market Support ya Resistance par na aaye, ya Liquidity sweep na ho, tab tak bada lot size mat laga. Hamesha **0.01 lot** se practice kar.")

    # --- HINGLISH TRADING PSYCHOLOGY & GUIDELINE ---
    st.markdown("---")
    st.markdown("""
    ### 🛑 Pro Trader Rules (Hinglish Guide):
    1. **Overtrade Bilkul Mat Kar:** Din me 1 ya 2 best setups ka wait kar. Agar loss ho jaye toh revenge trade mat le.
    2. **Lot Size Hamesha Chhota Rakh:** Exness ya kisi bhi broker par chote account ke liye **0.01 lot** hi best hai taaki market agar tere against bhi jaye toh account wash na ho.
    3. **Spread Ko Samjh:** Trade kholte hi minus (-) dikhe toh ghabrana mat, wo broker ka spread/commission hota hai jo market thoda favour me aate hi plus ho jayega.
    """)

    # Footer
    st.markdown("<p style='text-align: center; color: #8b949e;'>⚡ XAUUSD Institutional Pro Terminal | Built for Advanced Scalping & Swing Trading</p>", unsafe_allow_html=True)
