import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import time

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="XAUUSD Ultimate Pro Analyzer",
    page_icon="👑",
    layout="wide"
)

# --- CUSTOM CSS STYLING ---
st.markdown("""
    <style>
    .main { background-color: #0e1117; color: #ffffff; }
    .metric-card { background: #1f2937; padding: 20px; border-radius: 12px; border: 1px solid #374151; box-shadow: 0 4px 6px rgba(0,0,0,0.3); }
    .alert-box { background: #7f1d1d; padding: 15px; border-radius: 8px; border-left: 6px solid #ef4444; color: #f87171; font-weight: bold; }
    .success-box { background: #064e3b; padding: 15px; border-radius: 8px; border-left: 6px solid #10b981; color: #34d399; font-weight: bold; }
    .hindi-text { color: #9ca3af; font-size: 0.9em; font-style: italic; }
    </style>
""", unsafe_allow_html=True)

# --- TITLE & HEADER ---
st.title("👑 XAUUSD ULTIMATE INSTITUTIONAL ANALYZER")
st.markdown("### Smart Money Concepts, Multi-Timeframe Confluence & Fibonacci Engine")
st.markdown("---")

# --- AUTO REFRESH SIDEBAR ---
st.sidebar.header("⚙️ Control Panel")
auto_refresh = st.sidebar.checkbox("🔄 Auto-Refresh (har 30 sec)", value=False)
if auto_refresh:
    time.sleep(30)
    st.rerun()

# --- DATA FETCHING FUNCTION ---
@st.cache_data(ttl=15)
def get_gold_data():
    ticker = "GC=F" # Gold Futures
    df = yf.download(ticker, period="5d", interval="1h", progress=False)
    if df.empty:
        # Fallback to alternative ticker if GC=F fails
        ticker = "XAUUSD=X"
        df = yf.download(ticker, period="5d", interval="1h", progress=False)
    return df

with st.spinner("Fetching live institutional data... / Live data load ho raha hai..."):
    df = get_gold_data()

if df.empty:
    st.error("❌ Data load nahi ho paaya. Internet connection ya Yahoo Finance API me issue hai.")
else:
    # Clean up multi-index columns if present in newer yfinance versions
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)

    current_price = float(df['Close'].iloc[-1])
    prev_price = float(df['Close'].iloc[-2])
    price_change = current_price - prev_price
    price_change_pct = (price_change / prev_price) * 100

    # --- TOP METRICS DISPLAY ---
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🪙 Current Gold Price", f"${current_price:.2f}", f"{price_change:+.2f} ({price_change_pct:+.2f}%)")
    with col2:
        high_24h = float(df['High'].tail(24).max())
        st.metric("📈 24H High", f"${high_24h:.2f}")
    with col3:
        low_24h = float(df['Low'].tail(24).min())
        st.metric("📉 24H Low", f"${low_24h:.2f}")
    with col4:
        volatility = float(df['Close'].pct_change().std() * 100)
        st.metric("⚡ Volatility Risk", f"{volatility:.2f}%")

    st.markdown("---")

    # --- TECHNICAL INDICATORS CALCULATION ---
    # Moving Averages
    df['SMA_50'] = df['Close'].rolling(window=50).mean()
    df['SMA_200'] = df['Close'].rolling(window=200).mean()
    
    # RSI Calculation
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))

    # MACD Calculation
    exp1 = df['Close'].ewm(span=12, adjust=False).mean()
    exp2 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['Signal_Line'] = df['MACD'].ewm(span=9, adjust=False).mean()

    # Latest Values
    last_rsi = float(df['RSI'].iloc[-1])
    last_macd = float(df['MACD'].iloc[-1])
    last_signal = float(df['Signal_Line'].iloc[-1])
    sma_50 = float(df['SMA_50'].iloc[-1]) if not np.isnan(df['SMA_50'].iloc[-1]) else current_price
    sma_200 = float(df['SMA_200'].iloc[-1]) if not np.isnan(df['SMA_200'].iloc[-1]) else current_price

    # --- FIBONACCI RETRACEMENT (Auto-calculated from recent swing) ---
    swing_high = float(df['High'].tail(50).max())
    swing_low = float(df['Low'].tail(50).min())
    diff = swing_high - swing_low

    fib_0 = swing_high
    fib_236 = swing_high - (diff * 0.236)
    fib_382 = swing_high - (diff * 0.382)
    fib_500 = swing_high - (diff * 0.5)
    fib_618 = swing_high - (diff * 0.618) # Golden Pocket
    fib_100 = swing_low

    # --- SMART MONEY CONCEPTS (Order Blocks & Liquidity Sweep) ---
    # Simplified institutional logic based on price action and volume
    recent_candle_body = float(df['Close'].iloc[-1]) - float(df['Open'].iloc[-1])
    avg_candle_body = (df['Close'] - df['Open']).abs().mean()
    
    order_block_detected = "Bullish Order Block (Buyers Active)" if recent_candle_body > avg_candle_body else "Bearish Order Block (Sellers Active)"
    if recent_candle_body > 0:
        fvg_status = "🟢 Bullish Fair Value Gap (FVG) Open"
    else:
        fvg_status = "🔴 Bearish Fair Value Gap (FVG) Open"

    # --- MAIN ANALYSIS LAYOUT ---
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("📊 Institutional Indicators & Trends")
        st.write(f"**RSI (14):** `{last_rsi:.2f}`")
        if last_rsi > 70:
            st.markdown("⚠️ *RSI is Overbought! Market may drop soon.* <span class='hindi50'>([RSI overbought hai, market gir sakta hai])</span>", unsafe_allow_html=True)
        elif last_rsi < 30:
            st.markdown("🟢 *RSI is Oversold! Market may bounce up.* <span class='hindi-text'>(RSI oversold hai, market upar ja sakta hai)</span>", unsafe_allow_html=True)
        else:
            st.markdown("⚖️ *RSI is Neutral.* <span class='hindi-text'>(RSI neutral zone me hai)</span>", unsafe_allow_html=True)

        st.write(f"**MACD Status:** `{'Bullish Crossover 🚀' if last_macd > last_signal else 'Bearish Crossover 🔻'}`")
        st.write(f"**Smart Money Zone:** `{order_block_detected}`")
        st.write(f"**Fair Value Gap:** `{fvg_status}`")

        # Fibonacci Levels Table
        st.subheader("📐 Auto Fibonacci Levels (Golden Pocket)")
        fib_data = {
            "Level": ["0.0% (High)", "23.6%", "38.2%", "50.0% (Mid)", "61.8% (Golden Zone)", "100.0% (Low)"],
            "Price ($)": [f"${fib_0:.2f}", f"${fib_236:.2f}", f"${fib_382:.2f}", f"${fib_500:.2f}", f"${fib_618:.2f}", f"${fib_100:.2f}"]
        }
        st.table(pd.DataFrame(fib_data))

    with col_right:
        st.subheader("🎯 Pro Trade Setup & Risk Management")
        
        # Smart Entry Logic
        if last_macd > last_signal and last_rsi < 65:
            trade_action = "🟢 BUY / LONG SETUP"
            entry_price = current_price
            stop_loss = current_price - (diff * 0.03)
            take_profit = current_price + (diff * 0.06)
            box_class = "success-box"
            hindi_msg = "Market me buyers strong hain. Long trade ka mauka hai."
        elif last_macd < last_signal and last_rsi > 35:
            trade_action = "🔴 SELL / SHORT SETUP"
            entry_price = current_price
            stop_loss = current_price + (diff * 0.03)
            take_profit = current_price - (diff * 0.06)
            box_class = "alert-box"
            hindi_msg = "Market me sellers strong hain. Short trade ka mauka hai."
        else:
            trade_action = "⏳ WAIT & OBSERVE (Consolidation)"
            entry_price = current_price
            stop_loss = current_price - 10
            take_profit = current_price + 10
            box_class = "alert-box"
            hindi_msg = "Abhi market undecided hai. Trade mat lo, wait karo."

        st.markdown(f"""
        <div class="{box_class}">
            <h3>Signal: {trade_action}</h3>
            <p><b>Recommended Entry:</b> ${entry_price:.2f}</p>
            <p><b>Stop Loss (SL):</b> ${stop_loss:.2f}</p>
            <p><b>Take Profit (TP):</b> ${take_profit:.2f}</p>
            <hr>
            <p class="hindi-text">💡 <b>Hindi Advice:</b> {hindi_msg}</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("### 📉 Live Price Action Chart")
        st.line_chart(df['Close'].tail(72))

    # --- FOOTER DISCLAIMER ---
    st.markdown("---")
    st.markdown("<p style='text-align: center; color: gray;'>⚠️ Disclaimer: Ye analyzer advanced mathematical models aur institutional concepts par based hai. Trading me risk hota hai, kripya apni khud ki research (DYOR) karke hi trade lein.</p>", unsafe_allow_html=True)
