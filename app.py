import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime

st.set_page_config(page_title="Gold Pro Analyzer XAUUSD", page_icon="🥇", layout="centered")

st.markdown("""
    <h1 style='text-align: center; color: #ffd700;'>🥇 GOLD PRO ANALYZER (XAUUSD)</h1>
    <p style='text-align: center; color: #aaa;'>Advanced Live Market Analyzer • AI Trade Setup • Hindi/English</p>
    <hr>
""", unsafe_allow_html=True)

@st.cache_data(ttl=10) # Auto refresh every 10 seconds
def load_data():
    try:
        gold = yf.Ticker("GC=F")
        df = gold.history(period="5d", interval="1h")
        if df.empty:
            df = yf.Ticker("XAUUSD=X").history(period="5d", interval="1h")
        return df
    except:
        return pd.DataFrame()

df = load_data()

if df.empty:
    st.error("Market data fetch nahi ho paaya. Kripya thodi der baad try karein.")
else:
    current_price = float(df['Close'].iloc[-1])
    high_price = float(df['High'].max())
    low_price = float(df['Low'].min())
    
    # Indicators
    df['SMA_50'] = df['Close'].rolling(window=50).mean()
    df['SMA_200'] = df['Close'].rolling(window=200).mean()
    sma_50 = float(df['SMA_50'].iloc[-1]) if not pd.isna(df['SMA_50'].iloc[-1]) else current_price
    sma_200 = float(df['SMA_200'].iloc[-1]) if not pd.isna(df['SMA_200'].iloc[-1]) else current_price

    # RSI
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    current_rsi = float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else 50.0

    volatility = float(df['Close'].pct_change().std() * 100)

    # Trend & Bias
    if current_price > sma_50:
        trend_en = "BULLISH (UPTREND) 🚀"
        trend_hi = "तेजी का रुख (ऊपर की तरफ)"
        bias = "BUY / LONG"
    else:
        trend_en = "BEARISH (DOWNTREND) 🔻"
        trend_hi = "मंदी का रुख (नीचे की तरफ)"
        bias = "SELL / SHORT"

    # UI Display - Price Box
    st.markdown(f"""
        <div style='background-color: #1e1e1e; padding: 20px; border-radius: 10px; text-align: center; border: 2px solid #ffd700;'>
            <h3>Current Gold Price / मौजूदा भाव</h3>
            <h1 style='color: #00ffcc; font-size: 35px;'>${round(current_price, 2)}</h1>
            <p style='color: #888; font-size: 12px;'>Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Trade Setup Box
    st.subheader("🎯 Trade Setup & Risk Management")
    col1, col2 = st.columns(2)
    with col1:
        st.metric(label="Action / सिग्नल", value=bias)
        st.metric(label="Entry Price", value=f"${round(current_price, 2)}")
    with col2:
        if bias == "BUY / LONG":
            st.metric(label="Stop Loss (SL)", value=f"${round(current_price - (volatility * 15), 2)}")
            st.metric(label="Take Profit (TP)", value=f"${round(current_price + (volatility * 30), 2)}")
        else:
            st.metric(label="Stop Loss (SL)", value=f"${round(current_price + (volatility * 15), 2)}")
            st.metric(label="Take Profit (TP)", value=f"${round(current_price - (volatility * 30), 2)}")

    st.markdown("<hr>", unsafe_allow_html=True)

    # Trend & Status
    st.subheader("📊 Market Trend & Status")
    st.info(f"**English Trend:** {trend_en}\n\n**हिंदी ट्रेंड:** {trend_hi}")

    # RSI & Liquidity
    st.subheader("⚡ RSI & Liquidity Analysis")
    st.write(f"**RSI Value:** {round(current_rsi, 2)}")
    if current_rsi > 70:
        st.warning("⚠️ RSI is Overbought! Market may reverse downwards.")
    elif current_rsi < 30:
        st.success("✅ RSI is Oversold! Market may bounce upwards.")
    else:
        st.write("Market is in Neutral Zone.")

    st.write(f"**Market Volatility:** {round(volatility, 2)}%")
    if volatility > 1.0:
        st.error("⚠️ High Volatility / Potential Liquidity Sweep detected near key levels!")
    else:
        st.success("✅ Market is stable.")

    # Key Levels
    st.subheader("📈 Key Levels (Support & Resistance)")
    st.write(f"**Support (सपोर्ट):** ${round(low_prices if 'low_prices' in locals() else low_price, 2)}")
    st.write(f"**Resistance (रेजिस्टेंस):** ${round(high_price, 2)}")
    st.write(f"**50 SMA:** ${round(sma_50, 2)} | **200 SMA:** ${round(sma_200, 2)}")

    # Chart
    st.subheader("📉 Live Price Chart")
    st.line_chart(df['Close'])

