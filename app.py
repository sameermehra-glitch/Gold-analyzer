import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import datetime
import pytz

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="XAUUSD Global Pro Terminal & News",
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
    .signal-buy { background-color: #238636; color: white; padding: 10px; border-radius: 6px; text-align: center; font-weight: bold; }
    .signal-sell { background-color: #da3633; color: white; padding: 10px; border-radius: 6px; text-align: center; font-weight: bold; }
    .signal-wait { background-color: #9e6a03; color: white; padding: 10px; border-radius: 6px; text-align: center; font-weight: bold; }
    .session-box { background-color: #21262d; padding: 10px; border-radius: 8px; border-left: 4px solid #58a6ff; font-size: 14px; }
    </style>
""", unsafe_allow_html=True)

# --- HEADER ---
st.title("⚡ XAUUSD GLOBAL PRO TERMINAL & SESSION ANALYZER")
st.markdown("🔥 **Hinglish Pro Terminal:** Yahoo Data + London/NY Sessions + Smart Money Concepts & Live Market News.")

# --- LIVE MARKET SESSION CHECKER ---
def get_market_sessions():
    utc_now = datetime.datetime.now(pytz.utc)
    hour = utc_now.hour
    
    sessions = []
    # Sydney: 22:00 - 07:00 UTC
    # Tokyo: 00:00 - 09:00 UTC
    # London: 08:00 - 16:30 UTC
    # New York: 13:00 - 21:00 UTC
    
    if 0 <= hour < 9:
        sessions.append("🌏 Tokyo/Asian Session (Range Bound)")
    if 8 <= hour < 17:
        sessions.append("🇬🇧 London Session Active (High Volatility - Watch Gold Spikes!)")
    if 13 <= hour < 22:
        sessions.append("🇺🇸 New York Session Active (Major XAUUSD Moves & Liquidity Sweeps!)")
    
    if not sessions:
        sessions.append("🌙 Intermarket / Late NY Session (Low Liquidity)")
        
    return " | ".join(sessions)

# --- SIDEBAR CONTROLS ---
st.sidebar.header("⚙️ Terminal Settings")
timeframe = st.sidebar.selectbox("Select Timeframe", ["1m", "5m", "15m", "1h", "1d"], index=2)
auto_refresh = st.sidebar.checkbox("🔄 Auto-Refresh Data", value=True)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🌍 Live Market Sessions")
st.sidebar.markdown(f"<div class='session-box'>{get_market_sessions()}</div>", unsafe_allow_html=True)

# --- DATA FETCHER (Yahoo Finance + Backup) ---
@st.cache_data(ttl=10)
def load_data(tf):
    ticker = "GC=F" # Gold Futures
    period_map = {"1m": "1d", "5m": "5d", "15m": "5d", "1h": "1mo", "1d": "6mo"}
    interval_map = {"1m": "1m", "5m": "5m", "15m": "15m", "1h": "1h", "1d": "1d"}
    
    try:
        df = yf.download(ticker, period=period_map.get(tf, "5d"), interval=interval_map.get(tf, "15m"), progress=False)
        if df.empty:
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
    close = df['Close'].squeeze()
    high = df['High'].squeeze()
    low = df['Low'].squeeze()

    current_price = float(close.iloc[-1])
    prev_price = float(close.iloc[-2])
    price_change = current_price - prev_price
    pct_change = (price_change / prev_price) * 100

    # Moving Averages
    sma_50 = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else current_price
    sma_200 = float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else current_price

    # Safe RSI Calculation
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    rsi_series = 100 - (100 / (1 + rs))
    rsi = float(rsi_series.iloc[-1]) if not rsi_series.empty and not pd.isna(rsi_series.iloc[-1]) else 50.0

    # ATR Calculation
    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1]) if len(tr) >= 14 and not pd.isna(tr.rolling(14).mean().iloc[-1]) else (current_price * 0.005)

    # Support & Resistance
    resistance = float(high.tail(20).max())
    support = float(low.tail(20).min())

    # --- ADVANCED SM, FVG & LIQUIDITY SWEEP ---
    def check_liquidity_sweep(d_high, d_low, d_close):
        if len(d_close) < 10: return "No Sweep Detected"
        recent_high = d_high.iloc[-10:-2].max()
        recent_low = d_low.iloc[-10:-2].min()
        curr_h = d_high.iloc[-1]
        curr_l = d_low.iloc[-1]
        
        if curr_h > recent_high and d_close.iloc[-1] < recent_high:
            return "🚨 Bearish Liquidity Sweep (London/NY Trap for Buyers!)"
        elif curr_l < recent_low and d_close.iloc[-1] > recent_low:
            return "🚀 Bullish Liquidity Sweep / Stop Hunt (Smart Money Buy Zone!)"
        return "Stable Market Structure (No Sweep)"

    def check_fvg(d_high, d_low):
        if len(d_high) < 3: return "None"
        h1, l3 = d_high.iloc[-3], d_low.iloc[-1]
        l1, h3 = d_low.iloc[-3], d_high.iloc[-1]
        if l3 > h1: return f"🟢 Bullish FVG Zone @ ${h1:.2f} - ${l3:.2f}"
        if h3 < l1: return f"🔴 Bearish Fvg Zone @ ${h3:.2f} - ${l1:.2f}"
        return "No FVG (Fair Value Gap)"

    liquidity_status = check_liquidity_sweep(high, low, close)
    fvg_status = check_fvg(high, low)

    # --- TOP DASHBOARD METRICS ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("💰 Current Gold (XAUUSD)", f"${current_price:,.2f}", f"{pct_change:+.2f}%")
    col2.metric("📊 RSI (14)", f"{rsi:.1f}", "Overbought > 70 | Oversold < 30" if rsi > 70 or rsi < 30 else "Neutral Zone")
    col3.metric("🛡️ Support Level", f"${support:,.2f}", "Strong Buyer Area")
    col4.metric("⚔️ Resistance Level", f"${resistance:,.2f}", "Strong Seller Area")

    st.markdown("---")

    # --- LIVE FINANCIAL & LONDON NEWS TRACKER ---
    st.subheader("📰 Live Global & London/US Market News Watch")
    n_col1, n_col2 = st.columns(2)
    with n_col1:
        st.info("🇬🇧 **London Session Focus:** Watch out for UK CPI, PPI, or BOE Governor speeches. London open (8:00 UTC) par Gold me sudden false breakouts (liquidity sweeps) aate hain, unse bachein!")
    with n_col2:
        st.warning("🇺🇸 **US / New York Session Focus:** US Non-Farm Payrolls (NFP), CPI, and Fed Rate decisions dictate the major multi-thousand pips trend in XAUUSD. Avoid trading 15 mins before high-impact news!")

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
            st.warning("⚠️ Market sideways hai ya session transition chal raha hai. **Wait karo, overtrade mat karo!**")

    with t_col3:
        st.markdown("#### 🧠 Smart Money & Liquidity Analysis")
        st.write(f"**Liquidity Status:** {liquidity_status}")
        st.write(f"**Fair Value Gap (FVG):** {fvg_status}")
        st.info("💡 **Pro Tip:** London aur New York overlap ke time (13:00 to 16:00 UTC) sabse achhi movement milti hai XAUUSD me.")

    # --- HINGLISH TRADING PSYCHOLOGY ---
    st.markdown("---")
    st.markdown("""
    ### 🛑 Pro Trader Rules (Hinglish Guide):
    1. **London Open Trap:** London session shuru hote hi agar ekdum se spike aaye, toh foran trade mat le—wo aksar ek liquidity sweep (trap) hota hai.
    2. **Lot Size Hamesha Chhota Rakh:** Exness par small capital ke liye **0.01 lot** best hai taaki unexpected news spike se account safe rahe.
    3. **News Ke Time Dur Raho:** High impact news ke 10 minute pehle koi trade open mat karo.
    """)

    st.markdown("<p style='text-align: center; color: #8b949e;'>⚡ XAUUSD Global Pro Terminal | Powered by Yahoo Finance & Session Trackers</p>", unsafe_allow_html=True)
