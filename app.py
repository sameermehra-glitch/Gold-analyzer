import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
from streamlit_autorefresh import st_autorefresh

# Page Config
st.set_page_config(page_title="Pro Gold (XAUUSD) Analyzer", page_icon="📈", layout="wide")

# Auto-refresh every 30 seconds
st_autorefresh(interval=30000, key="datarefresh")

# Dark / Light Theme Styling
st.markdown("""
    <style>
    .main { background-color: #0e1117; color: #ffffff; }
    .stMetric { background-color: #1a1c23; padding: 15px; border-radius: 10px; border: 1px solid #30333d; }
    .card { background-color: #161920; padding: 20px; border-radius: 12px; border: 1px solid #2d3139; margin-bottom: 15px; }
    </style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=30)
def load_data():
    try:
        df = yf.download("GC=F", period="5d", interval="15m", progress=False)
        if df.empty:
            df = yf.download("XAUUSD=X", period="5d", interval="15m", progress=False)
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            
        df = df[['Open', 'High', 'Low', 'Close', 'Volume']].dropna()
        return df
    except Exception as e:
        return pd.DataFrame()

# Fair Value Gap (FVG) Detector
def fvg(df):
    if len(df) < 3: return "Analyzing..."
    h, l = df['High'], df['Low']
    for i in range(len(df)-2, 1, -1):
        if l.iloc[i-1] > h.iloc[i+1]:
            return f"Bullish FVG @ ${l.iloc[i-1]:,.2f}"
        if h.iloc[i-1] < l.iloc[i+1]:
            return f"Bearish FVG @ ${h.iloc[i-1]:,.2f}"
    return "No Active FVG"

# Liquidity Sweep Detector
def liquidity_sweep(df):
    if len(df) < 10: return "Monitoring..."
    recent_high = df['High'].iloc[-10:-1].max()
    recent_low = df['Low'].iloc[-10:-1].min()
    current_high = df['High'].iloc[-1]
    current_low = df['Low'].iloc[-1]
    current_close = df['Close'].iloc[-1]
    
    if current_high > recent_high and current_close < recent_high:
        return "⚠️ Bearish Liquidity Sweep (Buy Stop Hunted)"
    elif current_low < recent_low and current_close > recent_low:
        return "⚠️ Bullish Liquidity Sweep (Sell Stop Hunted)"
    return "No Sweep Detected"

def main():
    st.title("🏆 Pro Gold (XAUUSD) Institutional Analyzer")
    st.caption("Hinglish Institutional Setup • Real-time Data • Multi-Timeframe & FVG Logic")

    df = load_data()
    if df.empty:
        st.error("Live data load nahi ho pa raha hai. Please kuch der baad try karein.")
        return

    # Calculations
    current_price = float(df['Close'].iloc[-1])
    sma_50 = float(df['Close'].rolling(50).mean().iloc[-1]) if len(df) >= 50 else current_price
    sma_200 = float(df['Close'].rolling(200).mean().iloc[-1]) if len(df) >= 200 else current_price
    
    # Safe RSI Calculation
    delta = df['Close'].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss
    rsi_series = 100 - (100 / (1 + rs))
    rsi = float(rsi_series.iloc[-1]) if not np.isnan(rsi_series.iloc[-1]) else 50.0

    volatility = float((df['High'] - df['Low']).mean() / current_price * 100)

    # Support & Resistance
    support = float(df['Low'].tail(50).min())
    resistance = float(df['High'].tail(50).max())

    # Sidebar Settings for Risk Calculator
    st.sidebar.header("⚙️ Risk & Lot Manager")
    acc_bal = st.sidebar.number_input("Account Balance ($)", value=1000.0, step=100.0)
    risk_pct = st.sidebar.slider("Risk per Trade (%)", 0.5, 5.0, 1.0)
    risk_amount = acc_bal * (risk_pct / 100.0)

    # Main Metrics Dashboard
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("💰 Current Gold Price", f"${current_price:,.2f}")
    col2.metric("📊 RSI (14)", f"{rsi:.2f}", "Oversold < 30 | Overbought > 70")
    col3.metric("🛡️ Support Level", f"${support:,.2f}")
    col4.metric("⚔️ Resistance Level", f"${resistance:,.2f}")

    st.markdown("---")

    # Analysis Sections
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("### 📈 Trend & Technical Signals")
        if current_price > sma_50:
            trend_status = "🚀 Bullish Trend (Market Upar Jaane ki Sambhavna)"
        else:
            trend_status = "📉 Bearish Trend (Market Neeche Aane ki Sambhavna)"
        
        st.info(f"**Market Trend:** {trend_status}")
        st.write(f"**50-period SMA:** ${sma_50:,.2f}")
        st.write(f"**200-period SMA:** ${sma_200:,.2f}")
        
        # FVG and Liquidity Box
        st.markdown("### ⚡ Smart Money Concepts")
        st.write(f"**FVG (Fair Value Gap):** {fvg(df)}")
        st.write(f"**Liquidity Sweep:** {liquidity_sweep(df)}")

    with c2:
        st.markdown("### 🎯 Professional Trade Setup (SL & TP)")
        
        # Smart Trade Decision Logic
        if rsi < 35 and current_price <= support * 1.002:
            signal = "🟢 STRONG BUY (Oversold near Support)"
            sl = current_price - 5.00
            tp = current_price + 12.00
        elif rsi > 65 and current_price >= resistance * 0.998:
            signal = "🔴 STRONG SELL (Overbought near Resistance)"
            sl = current_price + 5.00
            tp = current_price - 12.00
        else:
            signal = "⏳ WAIT / NO TRADE (Market Consolidation)"
            sl = current_price - 8.00
            tp = current_price + 8.00

        st.success(f"**Signal Recommendation:** {signal}")
        st.write(f"**Suggested Stop Loss (SL):** `${sl:,.2f}`")
        st.write(f"**Suggested Take Profit (TP):** `${tp:,.2f}`")
        st.write(f"**Max Risk Capital:** `${risk_amount:.2f}` for this trade setup.")

        if volatility > 1.2:
            st.warning("⚠️ High Volatility! Chote lots ya strict SL ke sath trade karein.")
        else:
            st.info("✅ Market stable hai, normal trade setup follow kar sakte hain.")

    st.markdown("---")
    st.markdown("### 📉 Live Price Action Chart (15m)")
    st.line_chart(df['Close'])

if __name__ == '__main__':
    main()
