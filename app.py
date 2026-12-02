import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Pro XAUUSD Institutional Terminal",
    page_icon="🪙",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- DARK THEME CUSTOM CSS ---
st.markdown("""
    <style>
    .main { background-color: #0e1117; color: #ffffff; }
    .stMetric { background-color: #161b22; padding: 15px; border-radius: 10px; border: 1px: solid #30363d; }
    .card { background-color: #161b22; padding: 20px; border-radius: 12px; border: 1px solid #30363d; margin-bottom: 20px; }
    .success-box { background-color: #0f5132; color: #d1e7dd; padding: 15px; border-radius: 8px; }
    .warning-box { background-color: #664d03; color: #fff3cd; padding: 15px; border-radius: 8px; }
    .danger-box { background-color: #842029; color: #f8d7da; padding: 15px; border-radius: 8px; }
    </style>
""", unsafe_allow_html=True)

# --- DATA FETCHING ---
@st.cache_data(ttl=60)
def load_data(ticker="GC=F", interval="15m", period="5d"):
    try:
        df = yf.download(ticker, period=period, interval=interval, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df.dropna(inplace=True)
        return df
    except Exception as e:
        return pd.DataFrame()

# --- TECHNICAL INDICATORS ---
def calculate_indicators(df):
    if df.empty or len(df) < 50:
        return df
    
    # Moving Averages
    df['SMA_50'] = df['Close'].rolling(window=50).mean()
    df['SMA_200'] = df['Close'].rolling(window=200).mean() if len(df) >= 200 else df['Close'].rolling(window=len(df)).mean()
    
    # RSI (14)
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    
    # ATR (Average True Range for Dynamic Stop Loss)
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    df['ATR'] = true_range.rolling(14).mean()
    
    return df

# --- ADVANCED ANALYSIS FUNCTIONS ---
def check_fvg(df):
    if len(df) < 3:
        return "Not Enough Data"
    h = df['High']
    l = df['Low']
    for i in range(len(df)-2, 1, -1):
        if l.iloc[i-1] > h.iloc[i+1]:
            return f"🟢 Bullish FVG @ ${l.iloc[i-1]:,.2f}"
        elif h.iloc[i-1] < l.iloc[i+1]:
            return f"🔴 Bearish FVG @ ${h.iloc[i-1]:,.2f}"
    return "No Active FVG"

def check_liquidity_sweep(df):
    if len(df) < 10:
        return "Analyzing..."
    recent_high = df['High'].iloc[-10:-1].max()
    recent_low = df['Low'].iloc[-10:-1].min()
    current_high = df['High'].iloc[-1]
    current_low = df['Low'].iloc[-1]
    
    if current_high > recent_high and df['Close'].iloc[-1] < recent_high:
        return "⚠️ Bearish Liquidity Sweep (Trap Above High!)"
    elif current_low < recent_low and df['Close'].iloc[-1] > recent_low:
        return "⚡ Bullish Liquidity Sweep (Trap Below Low!)"
    return "No Sweep Detected"

def detect_order_block(df):
    if len(df) < 5:
        return "Neutral Zone"
    last_candle_close = df['Close'].iloc[-1]
    prev_open = df['Open'].iloc[-2]
    prev_close = df['Close'].iloc[-2]
    
    if prev_close < prev_open and last_candle_close > df['High'].iloc[-2]:
        return "🟢 Bullish Order Block (Institutional Buy Zone)"
    elif prev_close > prev_open and last_candle_close < df['Low'].iloc[-2]:
        return "🔴 Bearish Order Block (Institutional Sell Zone)"
    return "Consolidating Zone"

# --- MAIN APP INTERFACE ---
def main():
    st.title("🪙 XAUUSD Institutional Pro Terminal")
    st.markdown("Live Gold Market Analyzer with Smart Money Concepts (SMC), FVG, Liquidity Sweeps, and ATR Stop Loss.")
    
    # Sidebar Controls
    st.sidebar.header("⚙️ Terminal Settings")
    timeframe = st.sidebar.selectbox("Select Timeframe", ["5m", "15m", "1h", "4h"], index=1)
    auto_refresh = st.sidebar.checkbox("Auto Refresh Data", value=True)
    
    if auto_refresh:
        st.markdown("<meta http-equiv='refresh' content='60'>", unsafe_allow_html=True)
        st.sidebar.caption("🔄 Auto-refreshing every 60 seconds...")

    # Load Data
    with st.spinner("Fetching live gold quotes from global feeds..."):
        df = load_data(ticker="GC=F", interval=timeframe, period="5d")
        df = calculate_indicators(df)

    if df.empty:
        st.error("Data load failed! Please check your internet connection.")
        return

    current_price = float(df['Close'].iloc[-1])
    prev_price = float(df['Close'].iloc[-2])
    price_change = current_price - prev_price
    price_change_pct = (price_change / prev_price) * 100

    # Top Metrics Bar
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Current Gold Price (XAUUSD)", f"${current_price:,.2f}", f"{price_change:+.2f} ({price_change_pct:+.2f}%)")
    col2.metric("Relative Strength Index (RSI)", f"{df['RSI'].iloc[-1]:.2f}")
    col3.metric("ATR Volatility", f"${df['ATR'].iloc[-1]:.2f}")
    col4.metric("Market Sentiment", "BULLISH 🚀" if current_price > df['SMA_50'].iloc[-1] else "BEARISH 🔻")

    st.markdown("---")

    # SECTION 1: Advanced SMC & Institutional Analytics
    st.subheader("📊 Smart Money Concepts & Institutional Matrix")
    c1, c2, c3 = st.columns(3)
    
    with c1:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### 🌊 Liquidity & Traps")
        sweep_status = check_liquidity_sweep(df)
        st.write(f"**Status:** {sweep_status}")
        st.markdown("</div>", unsafe_allow_html=True)
        
    with c2:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### 🧲 Fair Value Gap (FVG)")
        fvg_status = check_fvg(df)
        st.write(f"**Zone:** {fvg_status}")
        st.markdown("</div>", unsafe_allow_html=True)

    with c3:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### 🏦 Order Blocks (OB)")
        ob_status = detect_order_block(df)
        st.write(f"**Action:** {ob_status}")
        st.markdown("</div>", unsafe_allow_html=True)

    # SECTION 2: Trade Setup & Dynamic Risk Management (ATR Based)
    st.subheader("🎯 Pro Trade Setup & ATR Risk Calculator")
    
    atr_val = df['ATR'].iloc[-1] if not np.isnan(df['ATR'].iloc[-1]) else 5.0
    
    t_col1, t_col2 = st.columns(2)
    with t_col1:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### 📈 Long (Buy) Setup")
        buy_entry = current_price
        buy_sl = buy_entry - (1.5 * atr_val)
        buy_tp1 = buy_entry + (2 * atr_val)
        buy_tp2 = buy_entry + (3.5 * atr_val)
        st.write(f"**Suggested Entry:** `${buy_entry:,.2f}`")
        st.write(f"**Dynamic Stop Loss (SL):** `${buy_sl:,.2f}` (-1.5 ATR)")
        st.write(f"**Take Profit 1 (TP1):** `${buy_tp1:,.2f}` (1:2 RR)")
        st.write(f"**Take Profit 2 (TP2):** `${buy_tp2:,.2f}` (1:3.5 RR)")
        st.markdown("</div>", unsafe_allow_html=True)

    with t_col2:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### 📉 Short (Sell) Setup")
        sell_entry = current_price
        sell_sl = sell_entry + (1.5 * atr_val)
        sell_tp1 = sell_entry - (2 * atr_val)
        sell_tp2 = sell_entry - (3.5 * atr_val)
        st.write(f"**Suggested Entry:** `${sell_entry:,.2f}`")
        st.write(f"**Dynamic Stop Loss (SL):** `${sell_sl:,.2f}` (+1.5 ATR)")
        st.write(f"**Take Profit 1 (TP1):** `${sell_tp1:,.2f}` (1:2 RR)")
        st.write(f"**Take Profit 2 (TP2):** `${sell_tp2:,.2f}` (1:3.5 RR)")
        st.markdown("</div>", unsafe_allow_html=True)

    # SECTION 3: Live Interactive Chart
    st.subheader("📈 Live XAUUSD Price Action Chart")
    chart_data = pd.DataFrame({
        'Close': df['Close'],
        'SMA 50': df['SMA_50'],
        'SMA 200': df['SMA_200']
    })
    st.line_chart(chart_data, height=450)

    # Disclaimer
    st.markdown("---")
    st.caption("⚠️ **Disclaimer:** Yeh terminal sirf advanced technical analysis aur educational purposes ke liye hai. Gold trading me high financial risk hota hai, apne risk management (Lot size & SL) ke sath hi trade karein.")

if __name__ == "__main__":
    main()
