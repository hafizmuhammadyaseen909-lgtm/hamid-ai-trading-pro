
import streamlit as st
import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
import requests
from PIL import Image

st.set_page_config(
    page_title="HAMID AI TRADING PRO",
    page_icon="📈",
    layout="wide"
)

st.title("🔥 HAMID AI TRADING PRO")
st.subheader("Candle Analysis | PHL Detector | BUY / SELL / WAIT")

PAIRS = [
    "EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD",
    "USD/CAD", "USD/CHF", "NZD/USD", "EUR/GBP",
    "EUR/JPY", "GBP/JPY", "EUR/CHF", "GBP/CHF",
    "AUD/JPY", "CAD/JPY", "CHF/JPY", "EUR/AUD",
    "GBP/AUD", "AUD/CAD", "AUD/NZD", "EUR/CAD"
]

YAHOO = {
    "EUR/USD": "EURUSD=X", "GBP/USD": "GBPUSD=X",
    "USD/JPY": "JPY=X", "AUD/USD": "AUDUSD=X",
    "USD/CAD": "CAD=X", "USD/CHF": "CHF=X",
    "NZD/USD": "NZDUSD=X", "EUR/GBP": "EURGBP=X",
    "EUR/JPY": "EURJPY=X", "GBP/JPY": "GBPJPY=X",
    "EUR/CHF": "EURCHF=X", "GBP/CHF": "GBPCHF=X",
    "AUD/JPY": "AUDJPY=X", "CAD/JPY": "CADJPY=X",
    "CHF/JPY": "CHFJPY=X", "EUR/AUD": "EURAUD=X",
    "GBP/AUD": "GBPAUD=X", "AUD/CAD": "AUDCAD=X",
    "AUD/NZD": "AUDNZD=X", "EUR/CAD": "EURCAD=X"
}

TIMEFRAMES = {
    "1m": 60, "2m": 120, "5m": 300,
    "15m": 900, "30m": 1800,
    "60m": 3600, "1d": 86400
}

st.markdown("### ⚙️ Trading Settings")

c1, c2, c3 = st.columns(3)

with c1:
    selected_pair = st.selectbox(
        "Currency Pair",
        PAIRS + [p + " OTC" for p in PAIRS]
    )

with c2:
    timeframe = st.selectbox(
        "Candle Timeframe",
        list(TIMEFRAMES.keys()),
        index=2
    )

with c3:
    expiry = st.selectbox(
        "Timer",
        ["5 sec", "10 sec", "15 sec", "30 sec",
         "1 min", "2 min", "5 min", "10 min",
         "15 min", "30 min", "1 hour"]
    )

st.info("Timer sirf selection hai. Ye Quotex par trade execute nahi karta.")

if "history" not in st.session_state:
    st.session_state.history = []


def get_otc_data(pair, interval):
    api_key = st.secrets.get("OTC_API_KEY", "")

    if not api_key:
        raise ValueError("OTC_API_KEY Streamlit Secrets mein nahi mili.")

    symbol = pair.replace("/", "").replace(" OTC", "_otc")

    url = "https://otcharts.com/v1/candles"

    response = requests.get(
        url,
        headers={"Authorization": f"Bearer {api_key}"},
        params={
            "venue": "quotex",
            "symbol": symbol,
            "tf": TIMEFRAMES[interval],
            "limit": 100
        },
        timeout=20
    )

    if response.status_code != 200:
        raise ValueError(
            f"OTCharts API error {response.status_code}: {response.text}"
        )

    result = response.json()
    candles = result.get("candles", [])

    if not candles:
        raise ValueError("API ne candles return nahi ki.")

    df = pd.DataFrame(candles)

    required = ["open", "high", "low", "close", "time"]
    if not all(col in df.columns for col in required):
        raise ValueError("API response ka candle format sahi nahi.")

    df = df.rename(columns={
        "open": "Open",
        "high": "High",
        "low": "Low",
        "close": "Close"
    })

    df.index = pd.to_datetime(df["time"], unit="s", utc=True)
    df = df[["Open", "High", "Low", "Close"]]
    return df.astype(float).sort_index()


def get_yahoo_data(pair, interval):
    period = "5d" if interval in [
        "1m", "2m", "5m", "15m", "30m"
    ] else "1mo"

    df = yf.download(
        YAHOO[pair],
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


if st.button("🔍 ANALYZE MARKET", type="primary",
             use_container_width=True):

    is_otc = selected_pair.endswith(" OTC")
    base_pair = selected_pair.replace(" OTC", "")

    try:
        with st.spinner("Market data load ho raha hai..."):

            if is_otc:
                df = get_otc_data(selected_pair, timeframe)
                data_source = "OTCharts - Quotex"
            else:
                df = get_yahoo_data(base_pair, timeframe)
                data_source = "Yahoo Finance"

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

                st.success("Data source: " + data_source)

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
                    st.success("PHL FOUND")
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

                st.caption(
                    "Experimental signals only. "
                    "No automatic trading or guaranteed accuracy."
                )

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
    st.info("Automatic screenshot AI analysis abhi connected nahi hai.")

st.divider()
st.markdown("### 📜 Signal History")

if st.session_state.history:
    st.dataframe(
        pd.DataFrame(st.session_state.history),
        use_container_width=True
    )
else:
    st.write("No signals recorded yet.")

st.caption("HAMID AI TRADING PRO | OTC data via OTCharts API.")
