
import streamlit as st
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt

st.set_page_config(
    page_title="HAMID AI TRADING PRO",
    page_icon="📈",
    layout="wide"
)

st.title("🔥 HAMID AI TRADING PRO")
st.subheader("1-Minute Candle Analysis | PHL Detector | BUY / SELL / WAIT")

st.warning(
    "OTC data is not connected. Yahoo Finance data is only for "
    "supported normal market pairs. Signals are educational, not guaranteed."
)

pairs = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "JPY=X",
    "AUD/USD": "AUDUSD=X",
    "USD/CAD": "CAD=X"
}

pair = st.selectbox("Select Pair", list(pairs.keys()))
period = st.selectbox("History", ["1d", "5d", "1mo"])

@st.cache_data(ttl=30)
def get_data(symbol, period):
    data = yf.download(
        symbol,
        period=period,
        interval="1m",
        progress=False
    )
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    return data.dropna()

if st.button("🔄 ANALYZE MARKET", type="primary"):
    with st.spinner("Analyzing candles..."):
        try:
            df = get_data(pairs[pair], period)

            if df.empty or len(df) < 25:
                st.error("Not enough market data. Try again later.")
                st.stop()

            df["EMA20"] = df["Close"].ewm(span=20).mean()
            df["EMA9"] = df["Close"].ewm(span=9).mean()

            last = df.iloc[-1]
            previous = df.iloc[-2]

            open_price = float(last["Open"])
            close_price = float(last["Close"])
            high = float(last["High"])
            low = float(last["Low"])
            ema20 = float(last["EMA20"])
            ema9 = float(last["EMA9"])

            body = abs(close_price - open_price)
            candle_range = max(high - low, 0.00000001)
            upper_wick = high - max(open_price, close_price)
            lower_wick = min(open_price, close_price) - low

            bullish = close_price > open_price
            bearish = close_price < open_price

            score = 0
            reasons = []

            if close_price > ema20:
                score += 1
                reasons.append("Price above EMA20")

            if close_price < ema20:
                score -= 1
                reasons.append("Price below EMA20")

            if ema9 > ema20:
                score += 1
                reasons.append("EMA9 bullish trend")

            if ema9 < ema20:
                score -= 1
                reasons.append("EMA9 bearish trend")

            if bullish and body / candle_range > 0.5:
                score += 1
                reasons.append("Strong bullish candle")

            if bearish and body / candle_range > 0.5:
                score -= 1
                reasons.append("Strong bearish candle")

            if lower_wick > body * 1.5 and bullish:
                score += 1
                reasons.append("Bullish rejection wick")

            if upper_wick > body * 1.5 and bearish:
                score -= 1
                reasons.append("Bearish rejection wick")

            if score >= 2:
                signal = "BUY"
            elif score <= -2:
                signal = "SELL"
            else:
                signal = "WAIT"

            confidence = min(95, int(abs(score) / 4 * 100))

            # PHL heuristic: three consecutive bullish candles
            last3 = df.tail(3)
            green_count = sum(
                float(row["Close"]) > float(row["Open"])
                for _, row in last3.iterrows()
            )
            phl = "Possible bullish PHL" if green_count == 3 else "No PHL confirmation"

            st.divider()
            st.subheader("📊 Market Results")

            c1, c2, c3 = st.columns(3)
            c1.metric("Latest Price", f"{close_price:.5f}")
            c2.metric("EMA20", f"{ema20:.5f}")
            c3.metric("Signal", signal)

            st.metric("Signal Score", f"{score:+d}")
            st.metric("Rule Agreement Score", f"{confidence}%")

            if signal == "BUY":
                st.success("BUY setup detected")
            elif signal == "SELL":
                st.error("SELL setup detected")
            else:
                st.warning("WAIT — clear confirmation nahi hai")

            st.write("**Analysis reasons:**")
            for reason in reasons:
                st.write("•", reason)

            st.write("**PHL Detector:**", phl)
            st.write("**Candle:**", "GREEN 🟢" if bullish else "RED 🔴" if bearish else "DOJI")

            st.write("**Upper Wick:**", round(upper_wick, 6))
            st.write("**Lower Wick:**", round(lower_wick, 6))

            fig, ax = plt.subplots(figsize=(12, 4))
            ax.plot(df.index, df["Close"], label="Price")
            ax.plot(df.index, df["EMA20"], label="EMA20")
            ax.legend()
            ax.set_title(pair + " - 1 Minute Analysis")
            ax.grid(True)
            st.pyplot(fig)
            plt.close(fig)

            st.caption(
                "Educational analysis only. Confidence is a rule-agreement "
                "score, not a verified probability of winning."
            )

        except Exception as e:
            st.error(f"Market data error: {e}")

st.divider()
st.caption("HAMID AI TRADING PRO | Manual analysis only | No auto trading")
