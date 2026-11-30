
import streamlit as st
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt
import requests
import streamlit as st
import requests

API_KEY = st.secrets["OTC_API_KEY"]

def get_otc_candles(symbol="EURUSD_otc", timeframe=60):
    url = "https://otcharts.com/v1/candles"

    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }

    params = {
        "venue": "quotex",
        "symbol": symbol,
        "tf": timeframe,
        "limit": 100
    }

    response = requests.get(
        url, headers=headers, params=params, timeout=15
    )
    response.raise_for_status()
    return response.json()["candles"]
from PIL import Image

st.set_page_config(
    page_title="HAMID AI TRADING PRO",
    page_icon="📈",
    layout="wide"
)

st.title("🔥 HAMID AI TRADING PRO")
st.subheader("OTC Candle Analysis | PHL Detector | BUY / SELL / WAIT")

st.info("Signals are educational only. They are not guaranteed trading advice.")

# ---------------- SETTINGS ----------------

market = st.selectbox(
    "Market Select",
    ["Quotex OTC API", "Normal Forex (Yahoo Finance)"]
)

if market == "Quotex OTC API":
    symbols = {
        "EUR/USD OTC": "EURUSD_otc",
        "GBP/USD OTC": "GBPUSD_otc",
        "USD/JPY OTC": "USDJPY_otc",
        "AUD/USD OTC": "AUDUSD_otc",
        "USD/CAD OTC": "USDCAD_otc",
        "EUR/GBP OTC": "EURGBP_otc"
    }

    pair_name = st.selectbox("Select OTC Pair", list(symbols.keys()))
    symbol = symbols[pair_name]

    timeframe = st.selectbox(
        "Timeframe",
        ["1 Minute", "5 Minutes", "15 Minutes"]
    )

    tf_values = {
        "1 Minute": 60,
        "5 Minutes": 300,
        "15 Minutes": 900
    }

    tf = tf_values[timeframe]

else:
    symbols = {
        "EUR/USD": "EURUSD=X",
        "GBP/USD": "GBPUSD=X",
        "USD/JPY": "JPY=X",
        "AUD/USD": "AUDUSD=X",
        "USD/CAD": "CAD=X",
        "EUR/GBP": "EURGBP=X"
    }

    pair_name = st.selectbox("Select Forex Pair", list(symbols.keys()))
    symbol = symbols[pair_name]

    timeframe = st.selectbox(
        "Timeframe",
        ["1 Minute", "5 Minutes", "15 Minutes", "1 Hour"]
    )

    yahoo_intervals = {
        "1 Minute": ("1m", "1d"),
        "5 Minutes": ("5m", "5d"),
        "15 Minutes": ("15m", "5d"),
        "1 Hour": ("60m", "1mo")
    }

# ---------------- DATA FUNCTIONS ----------------

def get_otc_data(symbol, tf):
    try:
        api_key = st.secrets.get("OTC_API_KEY", "")

        if not api_key:
            st.error(
                "OTC API key missing. Streamlit Cloud Secrets mein "
                "OTC_API_KEY add karein."
            )
            return None

        url = "https://otcharts.com/v1/candles"

        headers = {
            "Authorization": f"Bearer {api_key}"
        }

        params = {
            "venue": "quotex",
            "symbol": symbol,
            "tf": tf,
            "limit": 100
        }

        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=20
        )

        if response.status_code != 200:
            st.error(
                f"OTC API error {response.status_code}: "
                f"{response.text[:300]}"
            )
            return None

        result = response.json()
        candles = result.get("candles", [])

        if not candles:
            st.error("API se candle data nahi mila.")
            return None

        df = pd.DataFrame(candles)

        required = ["open", "high", "low", "close"]

        if not all(col in df.columns for col in required):
            st.error("API candle data ka format theek nahi hai.")
            return None

        if "time" in df.columns:
            df["time"] = pd.to_datetime(
                df["time"], unit="s", errors="coerce"
            )
            df = df.set_index("time")

        for col in required:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        df = df.dropna(subset=required)
        return df

    except Exception as e:
        st.error(f"OTC connection error: {e}")
        return None


def get_yahoo_data(symbol, timeframe):
    try:
        interval, period = yahoo_intervals[timeframe]

        df = yf.download(
            symbol,
            interval=interval,
            period=period,
            progress=False,
            auto_adjust=False
        )

        if df.empty:
            st.error("Yahoo Finance se data nahi mila.")
            return None

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.rename(columns=str.lower)
        return df.dropna()

    except Exception as e:
        st.error(f"Yahoo Finance error: {e}")
        return None


# ---------------- CANDLE ANALYSIS ----------------

def analyze_candles(df):
    df = df.copy()

    df["EMA20"] = df["close"].ewm(span=20, adjust=False).mean()

    last = df.iloc[-1]

    candle_body = abs(last["close"] - last["open"])
    upper_wick = last["high"] - max(last["open"], last["close"])
    lower_wick = min(last["open"], last["close"]) - last["low"]

    if last["close"] > last["open"]:
        candle_color = "GREEN"
    elif last["close"] < last["open"]:
        candle_color = "RED"
    else:
        candle_color = "DOJI"

    if last["close"] > last["EMA20"] and candle_color == "GREEN":
        signal = "BUY"
        reason = "Price EMA20 se upar aur latest candle green hai."

    elif last["close"] < last["EMA20"] and candle_color == "RED":
        signal = "SELL"
        reason = "Price EMA20 se neeche aur latest candle red hai."

    else:
        signal = "WAIT"
        reason = "Candle aur EMA direction match nahi kar rahe."

    # Simple PHL heuristic
    phl = "NOT DETECTED"

    if len(df) >= 4:
        recent = df.tail(4)
        first = recent.iloc[0]
        next_three = recent.iloc[1:]

        first_lower_wick = (
            first["low"] < min(first["open"], first["close"])
        )

        three_green = all(
            row["close"] > row["open"]
            for _, row in next_three.iterrows()
        )

        if first_lower_wick and three_green:
            phl = "POSSIBLE PHL PATTERN"

    return {
        "price": last["close"],
        "ema": last["EMA20"],
        "color": candle_color,
        "body": candle_body,
        "upper": upper_wick,
        "lower": lower_wick,
        "signal": signal,
        "reason": reason,
        "phl": phl
    }


# ---------------- LOAD DATA ----------------

if st.button("🔄 GET LIVE CANDLES", type="primary", use_container_width=True):

    if market == "Quotex OTC API":
        df = get_otc_data(symbol, tf)
    else:
        df = get_yahoo_data(symbol, timeframe)

    if df is not None and len(df) >= 2:

        result = analyze_candles(df)

        st.divider()
        st.header(f"📊 {pair_name} Analysis")

        col1, col2, col3 = st.columns(3)

        col1.metric("Latest Price", f"{result['price']:.5f}")
        col2.metric("EMA 20", f"{result['ema']:.5f}")
        col3.metric("Candle", result["color"])

        st.divider()
        st.subheader("🎯 Trading Signal")

        if result["signal"] == "BUY":
            st.success("🟢 BUY")
        elif result["signal"] == "SELL":
            st.error("🔴 SELL")
        else:
            st.warning("🟡 WAIT")

        st.write("Reason:", result["reason"])

        col4, col5, col6 = st.columns(3)
        col4.metric("Candle Body", f"{result['body']:.5f}")
        col5.metric("Upper Wick", f"{result['upper']:.5f}")
        col6.metric("Lower Wick", f"{result['lower']:.5f}")

        st.subheader("PHL Detector")
        st.write(result["phl"])

        st.subheader("📈 Candle Chart")

        fig, ax = plt.subplots(figsize=(12, 4))
        ax.plot(df.index, df["close"], label="Close")
        ax.plot(df.index, df["EMA20"], label="EMA 20")
        ax.set_title(pair_name)
        ax.legend()
        ax.grid(True)

        st.pyplot(fig)
        plt.close(fig)

        st.caption(
            "Analysis is based on the candles returned by the selected data source. "
            "It does not guarantee the next candle direction."
        )

    elif df is not None:
        st.error("Analysis ke liye kam az kam 2 candles zaroori hain.")


# ---------------- SCREENSHOT UPLOAD ----------------

st.divider()
st.header("📷 Chart Screenshot")

uploaded_file = st.file_uploader(
    "Quotex chart screenshot upload karein",
    type=["png", "jpg", "jpeg"]
)

if uploaded_file:
    image = Image.open(uploaded_file)
    st.image(image, caption="Uploaded chart screenshot", use_container_width=True)
    st.info(
        "Screenshot abhi sirf display hota hai. "
        "Automatic image-based AI analysis is version mein connected nahi hai."
    )

st.divider()
st.caption("HAMID AI TRADING PRO | Educational analysis only")
