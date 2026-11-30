
import streamlit as st
import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image

st.set_page_config(
    page_title="HAMID AI TRADING PRO",
    page_icon="📈",
    layout="wide"
)

st.title("🔥 HAMID AI TRADING PRO")
st.subheader("Candle Analysis | PHL Detector | BUY / SELL / WAIT")

PAIRS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "JPY=X",
    "AUD/USD": "AUDUSD=X",
    "USD/CAD": "CAD=X",
    "USD/CHF": "CHF=X",
    "NZD/USD": "NZDUSD=X",
    "EUR/GBP": "EURGBP=X",
    "EUR/JPY": "EURJPY=X",
    "GBP/JPY": "GBPJPY=X",
    "EUR/CHF": "EURCHF=X",
    "GBP/CHF": "GBPCHF=X",
    "AUD/JPY": "AUDJPY=X",
    "CAD/JPY": "CADJPY=X",
    "CHF/JPY": "CHFJPY=X",
    "EUR/AUD": "EURAUD=X",
    "GBP/AUD": "GBPAUD=X",
    "AUD/CAD": "AUDCAD=X",
    "AUD/NZD": "AUDNZD=X",
    "EUR/CAD": "EURCAD=X"
}

OTC_PAIRS = [
    "EUR/USD OTC", "GBP/USD OTC", "USD/JPY OTC",
    "AUD/USD OTC", "USD/CAD OTC", "USD/CHF OTC",
    "NZD/USD OTC", "EUR/GBP OTC", "EUR/JPY OTC",
    "GBP/JPY OTC", "EUR/CHF OTC", "GBP/CHF OTC",
    "AUD/JPY OTC", "CAD/JPY OTC", "CHF/JPY OTC",
    "EUR/AUD OTC", "GBP/AUD OTC", "AUD/CAD OTC",
    "AUD/NZD OTC"
]

# MAIN DASHBOARD CONTROLS
st.markdown("### ⚙️ Trading Settings")

c1, c2, c3 = st.columns(3)

with c1:
    selected_pair = st.selectbox(
        "🌍 Select Currency Pair",
        list(PAIRS.keys()) + OTC_PAIRS
    )

with c2:
    timeframe = st.selectbox(
        "🕯️ Candle Timeframe",
        ["1m", "2m", "5m", "15m", "30m", "60m", "1d"],
        index=2
    )

with c3:
    expiry = st.selectbox(
        "⏱️ Timer",
        ["5 sec", "10 sec", "15 sec", "30 sec",
         "1 min", "2 min", "5 min", "10 min",
         "15 min", "30 min", "1 hour", "2 hours"]
    )

st.info("Timer is a selection setting only. It does not execute trades or control Quotex expiry.")

if "history" not in st.session_state:
    st.session_state.history = []

def get_data(symbol, interval):
    period = "5d" if interval in ["1m", "2m", "5m", "15m", "30m"] else "1mo"
    df = yf.download(
        symbol,
        period=period,
        interval=interval,
        progress=False,
        auto_adjust=False
    )

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df.dropna()

def detect_phl(df):
    if len(df) < 4:
        return False

    four = df.tail(4)
    first = four.iloc[0]

    o = float(first["Open"])
    c = float(first["Close"])
    low = float(first["Low"])

    body = abs(c - o)
    lower = min(o, c) - low

    first_green = c > o
    first_lower_wick = lower > max(body * 0.05, 1e-10)

    next_three_green = True

    for _, candle in four.iloc[1:].iterrows():
        o = float(candle["Open"])
        c = float(candle["Close"])
        h = float(candle["High"])
        l = float(candle["Low"])

        body = abs(c - o)
        upper = h - max(o, c)
        lower = min(o, c) - l

        tiny_wicks = (
            upper <= max(body * 0.03, 1e-10)
            and lower <= max(body * 0.03, 1e-10)
        )

        if c <= o or not tiny_wicks:
            next_three_green = False
            break

    return first_green and first_lower_wick and next_three_green

if st.button("🔍 ANALYZE MARKET", type="primary", use_container_width=True):

    if selected_pair in OTC_PAIRS:
        st.warning("OTC DATA NOT CONNECTED")
        st.write("Quotex ka official OTC live feed connected nahi hai. Fake OTC prices nahi dikhaye jayenge.")

    else:
        with st.spinner("Market data load ho raha hai..."):
            try:
                df = get_data(PAIRS[selected_pair], timeframe)

                if df.empty or len(df) < 25:
                    st.error("Data available nahi. Doosra timeframe try karein.")

                else:
                    df["EMA20"] = df["Close"].ewm(span=20).mean()

                    last = df.iloc[-1]

                    o = float(last["Open"])
                    c = float(last["Close"])
                    h = float(last["High"])
                    l = float(last["Low"])
                    ema = float(last["EMA20"])

                    body = abs(c - o)
                    upper = h - max(o, c)
                    lower = min(o, c) - l

                    phl = detect_phl(df)

                    if phl:
                        signal = "BUY SETUP - PHL"
                    elif c > o and c > ema and lower > body * 0.2:
                        signal = "BUY SETUP"
                    elif c < o and c < ema and upper > body * 0.2:
                        signal = "SELL SETUP"
                    else:
                        signal = "WAIT"

                    st.markdown("### 📊 Market Analysis")

                    a, b, d = st.columns(3)
                    a.metric("Latest Price", f"{c:.6f}")
                    b.metric("EMA 20", f"{ema:.6f}")
                    d.metric(
                        "Candle",
                        "GREEN" if c > o else "RED" if c < o else "DOJI"
                    )

                    st.markdown("### 🎯 Trading Signal")

                    if "BUY" in signal:
                        st.success(signal)
                    elif "SELL" in signal:
                        st.error(signal)
                    else:
                        st.warning(signal)

                    st.markdown("### 🕯️ Wick & Body Analysis")

                    a, b, d = st.columns(3)
                    a.metric("Body", f"{body:.6f}")
                    b.metric("Upper Wick", f"{upper:.6f}")
                    d.metric("Lower Wick", f"{lower:.6f}")

                    st.markdown("### 🔎 PHL Pattern Detector")

                    if phl:
                        st.success("PHL FOUND: First green candle has a lower wick, followed by 3 green candles with very small wicks.")
                    else:
                        st.info("PHL pattern not found.")

                    st.markdown("### 📈 Candle Chart")

                    fig, ax = plt.subplots(figsize=(12, 4))
                    ax.plot(df.index, df["Close"], label="Close")
                    ax.plot(df.index, df["EMA20"], label="EMA 20")
                    ax.set_title(selected_pair + " - " + timeframe)
                    ax.legend()
                    ax.grid(True)
                    fig.autofmt_xdate()
                    st.pyplot(fig)
                    plt.close(fig)

                    st.session_state.history.append({
                        "Time": pd.Timestamp.now().strftime("%H:%M:%S"),
                        "Pair": selected_pair,
                        "Timeframe": timeframe,
                        "Signal": signal,
                        "Result": "Pending"
                    })

                    st.caption("Signals are experimental and not guaranteed. No automatic trading.")

            except Exception as e:
                st.error("Market data error: " + str(e))

st.divider()

st.markdown("### 📷 Screenshot Upload")

uploaded = st.file_uploader(
    "Upload Quotex candle screenshot",
    type=["png", "jpg", "jpeg"]
)

if uploaded:
    img = Image.open(uploaded)
    st.image(img, caption="Uploaded Chart", use_container_width=True)
    st.info("Screenshot uploaded. Automatic AI image recognition is not connected yet.")

st.divider()

st.markdown("### 📜 Signal History")

if st.session_state.history:
    st.dataframe(
        pd.DataFrame(st.session_state.history),
        use_container_width=True
    )
else:
    st.write("No signals recorded yet.")

st.caption("HAMID AI TRADING PRO | Normal pair data from Yahoo Finance. Quotex OTC feed is not connected.")
