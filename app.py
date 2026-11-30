

import streamlit as st
import yfinance as yf
import pandas as pd
from PIL import Image

st.set_page_config(page_title="HAMID AI TRADING PRO", page_icon="📈", layout="wide")

st.title("🔥 HAMID AI TRADING PRO")
st.caption("Candle Analysis | PHL Detector | BUY / SELL / WAIT")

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

st.sidebar.header("⚙️ Trading Settings")
selected_pair = st.sidebar.selectbox(
    "Select Pair", list(PAIRS.keys()) + OTC_PAIRS
)

timeframe = st.sidebar.selectbox(
    "Candle Timeframe",
    ["1m", "2m", "5m", "15m", "30m", "60m", "1d"],
    index=2
)

expiry = st.sidebar.selectbox(
    "Timer / Expiry Selection",
    ["5 sec", "10 sec", "15 sec", "30 sec", "1 min",
     "2 min", "5 min", "10 min", "15 min",
     "30 min", "1 hour", "2 hours"]
)

st.info("Timer selection is a setting only. It does not execute trades or start an automatic expiry timer.")

if "history" not in st.session_state:
    st.session_state.history = []

if "last_signal" not in st.session_state:
    st.session_state.last_signal = None

@st.cache_data(ttl=30)
def get_market_data(symbol, interval):
    period = "5d" if interval == "1m" else "1mo"
    data = yf.download(
        symbol,
        period=period,
        interval=interval,
        progress=False,
        auto_adjust=False
    )
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    return data.dropna()

def detect_phl(data):
    if len(data) < 4:
        return False

    candles = data.tail(4)

    first = candles.iloc[0]
    first_open = float(first["Open"])
    first_close = float(first["Close"])
    first_low = float(first["Low"])

    first_body = abs(first_close - first_open)
    first_lower_wick = min(first_open, first_close) - first_low

    first_is_green = first_close > first_open
    first_has_lower_wick = first_lower_wick > max(first_body * 0.05, 1e-10)

    next_three_valid = True

    for _, candle in candles.iloc[1:].iterrows():
        o = float(candle["Open"])
        c = float(candle["Close"])
        h = float(candle["High"])
        l = float(candle["Low"])

        body = abs(c - o)
        upper_wick = h - max(o, c)
        lower_wick = min(o, c) - l

        green = c > o
        tiny_wicks = (
            upper_wick <= max(body * 0.03, 1e-10)
            and lower_wick <= max(body * 0.03, 1e-10)
        )

        if not green or not tiny_wicks:
            next_three_valid = False
            break

    return first_is_green and first_has_lower_wick and next_three_valid

if selected_pair in OTC_PAIRS:
    st.warning("OTC DATA NOT CONNECTED")
    st.write("Quotex ka official OTC live price feed connected nahi hai. Is liye OTC ke fake prices ya signals nahi dikhaye jayenge.")

else:
    if st.button("🔍 ANALYZE MARKET", type="primary", use_container_width=True):
        with st.spinner("Market data load ho raha hai..."):
            try:
                df = get_market_data(PAIRS[selected_pair], timeframe)

                if df.empty or len(df) < 25:
                    st.error("Market data available nahi. Doosra timeframe try karein.")
                else:
                    df["EMA20"] = df["Close"].ewm(span=20).mean()

                    last = df.iloc[-1]
                    previous = df.iloc[-2]

                    o = float(last["Open"])
                    c = float(last["Close"])
                    h = float(last["High"])
                    l = float(last["Low"])

                    body = abs(c - o)
                    upper_wick = h - max(o, c)
                    lower_wick = min(o, c) - l
                    ema = float(last["EMA20"])

                    phl = detect_phl(df)

                    if phl:
                        signal = "BUY SETUP - PHL"
                    elif c > o and c > ema and lower_wick > body * 0.2:
                        signal = "BUY SETUP"
                    elif c < o and c < ema and upper_wick > body * 0.2:
                        signal = "SELL SETUP"
                    else:
                        signal = "WAIT"

                    st.session_state.last_signal = signal
                    st.session_state.history.append({
                        "Time": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Pair": selected_pair,
                        "Timeframe": timeframe,
                        "Signal": signal,
                        "Result": "Pending"
                    })

                    st.subheader("📊 Market Analysis")
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Latest Price", f"{c:.6f}")
                    col2.metric("EMA 20", f"{ema:.6f}")
                    col3.metric("Candle", "GREEN" if c > o else "RED" if c < o else "DOJI")

                    st.subheader("🎯 Signal")
                    if "BUY" in signal:
                        st.success(signal)
                    elif "SELL" in signal:
                        st.error(signal)
                    else:
                        st.warning(signal)

                    st.subheader("🕯️ Wick & Body Analysis")
                    st.write(f"Body: {body:.6f}")
                    st.write(f"Upper wick: {upper_wick:.6f}")
                    st.write(f"Lower wick: {lower_wick:.6f}")

                    st.subheader("🔎 PHL Detector")
                    if phl:
                        st.success("PHL pattern found: 1 green candle with lower wick, followed by 3 green candles with very small wicks.")
                    else:
                        st.info("PHL pattern not found.")

                    st.subheader("📈 Candle Price Chart")
                    st.line_chart(df[["Close", "EMA20"]].tail(100))

            except Exception as error:
                st.error(f"Data error: {error}")
                st.info("Internet connection ya market data availability check karein.")

st.divider()
st.subheader("📷 Screenshot Upload")
uploaded_image = st.file_uploader(
    "Upload Quotex chart screenshot",
    type=["png", "jpg", "jpeg"]
)
if uploaded_image:
    image = Image.open(uploaded_image)
    st.image(image, caption="Uploaded Chart", use_container_width=True)
    st.caption("Screenshot upload hota hai; automatic AI image recognition abhi connected nahi hai.")

st.divider()
st.subheader("📜 Signal History")

if st.session_state.history:
    st.dataframe(
        pd.DataFrame(st.session_state.history),
        use_container_width=True
    )

    st.write("Latest signal ka result record karein:")
    result = st.selectbox("Trade result", ["Pending", "Win", "Loss"])
    if st.button("Save Result"):
        st.session_state.history[-1]["Result"] = result
        st.success("Result updated.")
else:
    st.write("Abhi koi signal history nahi.")

st.caption("⚠️ Educational tool only. Signals are experimental, not guaranteed. No automatic trading.")
st.caption("Normal currency data Yahoo Finance se aata hai, Quotex exact feed se nahi.")
