
import streamlit as st
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt
import requests
import base64
from PIL import Image
from io import BytesIO

st.set_page_config(
    page_title="HAMID AI TRADING PRO",
    page_icon="📈",
    layout="wide"
)

st.title("🔥 HAMID AI TRADING PRO")
st.subheader("OTC Data | AI Screenshot Analysis | PHL | BUY / SELL / WAIT")
st.info("Educational analysis only. No signal guarantees profit.")

# ---------------- API KEYS ----------------

def get_secret(name):
    try:
        return st.secrets.get(name, "")
    except Exception:
        return ""

# ---------------- OTC API ----------------

def get_otc_data(symbol, timeframe):
    api_key = get_secret("OTC_API_KEY")

    if not api_key:
        st.error("OTC_API_KEY missing in Streamlit Secrets.")
        return None

    url = "https://otcharts.com/v1/candles"

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    params = {
        "venue": "quotex",
        "symbol": symbol,
        "tf": timeframe,
        "limit": 100
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=20
        )

        if response.status_code != 200:
            st.error(
                f"OTC API Error {response.status_code}: "
                f"{response.text[:300]}"
            )
            return None

        candles = response.json().get("candles", [])

        if not candles:
            st.error("OTC candles nahi mile.")
            return None

        df = pd.DataFrame(candles)

        required = ["open", "high", "low", "close"]

        if not all(col in df.columns for col in required):
            st.error("OTC candle format incorrect hai.")
            return None

        if "time" in df.columns:
            df["time"] = pd.to_datetime(
                df["time"], unit="s", errors="coerce"
            )
            df = df.set_index("time")

        for col in required:
            df[col] = pd.to_numeric(
                df[col], errors="coerce"
            )

        return df.dropna(subset=required).sort_index()

    except Exception as e:
        st.error(f"OTC connection error: {e}")
        return None

# ---------------- YAHOO DATA ----------------

def get_yahoo_data(symbol, timeframe):

    intervals = {
        "1 Minute": ("1m", "1d"),
        "5 Minutes": ("5m", "5d"),
        "15 Minutes": ("15m", "5d"),
        "1 Hour": ("60m", "1mo")
    }

    try:
        interval, period = intervals[timeframe]

        df = yf.download(
            symbol,
            interval=interval,
            period=period,
            progress=False,
            auto_adjust=False
        )

        if df.empty:
            st.error("Yahoo Finance data nahi mila.")
            return None

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df.columns = [str(c).lower() for c in df.columns]

        return df.dropna()

    except Exception as e:
        st.error(f"Yahoo Finance error: {e}")
        return None

# ---------------- CANDLE ANALYSIS ----------------

def analyze_candles(df):

    df = df.copy()

    df["EMA20"] = df["close"].ewm(
        span=20, adjust=False
    ).mean()

    last = df.iloc[-1]

    body = abs(last["close"] - last["open"])

    upper = (
        last["high"] -
        max(last["open"], last["close"])
    )

    lower = (
        min(last["open"], last["close"]) -
        last["low"]
    )

    if last["close"] > last["open"]:
        color = "GREEN"
    elif last["close"] < last["open"]:
        color = "RED"
    else:
        color = "DOJI"

    if last["close"] > last["EMA20"] and color == "GREEN":
        signal = "BUY"
        reason = "Price EMA20 se upar aur candle green hai."

    elif last["close"] < last["EMA20"] and color == "RED":
        signal = "SELL"
        reason = "Price EMA20 se neeche aur candle red hai."

    else:
        signal = "WAIT"
        reason = "Candle aur EMA direction match nahi kar rahe."

    phl = "NOT DETECTED"

    if len(df) >= 4:

        recent = df.tail(4)
        first = recent.iloc[0]
        next_three = recent.iloc[1:]

        first_lower_wick = (
            first["low"] <
            min(first["open"], first["close"])
        )

        three_green = all(
            row["close"] > row["open"]
            for _, row in next_three.iterrows()
        )

        if first_lower_wick and three_green:
            phl = "POSSIBLE PHL PATTERN"

    result = {
        "price": last["close"],
        "ema": last["EMA20"],
        "color": color,
        "body": body,
        "upper": upper,
        "lower": lower,
        "signal": signal,
        "reason": reason,
        "phl": phl
    }

    return df, result

# ---------------- MARKET SETTINGS ----------------

market = st.selectbox(
    "Select Market",
    ["Quotex OTC API", "Normal Forex"]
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

    pair_name = st.selectbox(
        "Select OTC Pair",
        list(symbols.keys())
    )

    symbol = symbols[pair_name]

    timeframe = st.selectbox(
        "Select Timeframe",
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

    pair_name = st.selectbox(
        "Select Forex Pair",
        list(symbols.keys())
    )

    symbol = symbols[pair_name]

    timeframe = st.selectbox(
        "Select Timeframe",
        ["1 Minute", "5 Minutes", "15 Minutes", "1 Hour"]
    )

# ---------------- GET MARKET DATA ----------------

if st.button(
    "🔄 GET LIVE CANDLES",
    type="primary",
    use_container_width=True
):

    if market == "Quotex OTC API":
        df = get_otc_data(symbol, tf)
    else:
        df = get_yahoo_data(symbol, timeframe)

    if df is not None and len(df) >= 2:

        df, result = analyze_candles(df)

        st.session_state["market_df"] = df
        st.session_state["market_result"] = result
        st.session_state["pair_name"] = pair_name

    elif df is not None:
        st.error("Kam az kam 2 candles zaroori hain.")

# ---------------- SHOW MARKET ANALYSIS ----------------

if "market_result" in st.session_state:

    result = st.session_state["market_result"]
    df = st.session_state["market_df"]

    st.divider()
    st.header("📊 " + st.session_state["pair_name"])

    c1, c2, c3 = st.columns(3)

    c1.metric("Latest Price", f"{result['price']:.5f}")
    c2.metric("EMA20", f"{result['ema']:.5f}")
    c3.metric("Candle", result["color"])

    st.subheader("🎯 Trading Signal")

    if result["signal"] == "BUY":
        st.success("🟢 BUY")
    elif result["signal"] == "SELL":
        st.error("🔴 SELL")
    else:
        st.warning("🟡 WAIT")

    st.write("Reason:", result["reason"])

    c4, c5, c6 = st.columns(3)

    c4.metric("Candle Body", f"{result['body']:.5f}")
    c5.metric("Upper Wick", f"{result['upper']:.5f}")
    c6.metric("Lower Wick", f"{result['lower']:.5f}")

    st.subheader("PHL Detector")
    st.write(result["phl"])

    st.subheader("📈 Candle Chart")

    fig, ax = plt.subplots(figsize=(12, 4))

    ax.plot(df.index, df["close"], label="Close")
    ax.plot(df.index, df["EMA20"], label="EMA20")

    ax.legend()
    ax.grid(True)

    st.pyplot(fig)
    plt.close(fig)

# ---------------- GEMINI AI SCREENSHOT ----------------

def analyze_screenshot(image_bytes, mime_type):

    api_key = get_secret("GEMINI_API_KEY")

    if not api_key:
        st.error("GEMINI_API_KEY missing in Secrets.")
        return None

    image_base64 = base64.b64encode(
        image_bytes
    ).decode("utf-8")

    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/models/gemini-3.8-flash:generateContent"
    )

    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json"
    }

    prompt = """
    You are a careful trading chart image analyst.

    Analyze only what is clearly visible in the screenshot.

    Explain:
    1. Candle direction and structure.
    2. Visible market trend.
    3. Support and resistance if clearly visible.
    4. Possible bullish or bearish candle patterns.
    5. Whether the chart is unclear.

    Give an educational conclusion:
    BUY, SELL, or WAIT.

    Explain the reason.
    If evidence is unclear, choose WAIT.
    Never invent prices or indicators.
    Never promise profit or accuracy.
    """

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": image_base64
                        }
                    }
                ]
            }
        ]
    }

    try:

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code != 200:
            st.error(
                f"Gemini API Error {response.status_code}: "
                f"{response.text[:500]}"
            )
            return None

        data = response.json()

        return (
            data["candidates"][0]
            ["content"]["parts"][0]["text"]
        )

    except Exception as e:
        st.error(f"Gemini connection error: {e}")
        return None

# ---------------- SCREENSHOT UPLOAD ----------------

st.divider()
st.header("📷 AI Screenshot Analysis")

uploaded_file = st.file_uploader(
    "Upload Quotex chart screenshot",
    type=["png", "jpg", "jpeg"]
)

if uploaded_file:

    image_bytes = uploaded_file.getvalue()
    mime_type = uploaded_file.type

    try:

        img = Image.open(BytesIO(image_bytes))

        st.image(
            img,
            caption="Your uploaded chart",
            use_container_width=True
        )

        if st.button(
            "🤖 ANALYZE SCREENSHOT WITH AI",
            type="primary",
            use_container_width=True
        ):

            with st.spinner("AI screenshot analyze kar raha hai..."):

                ai_result = analyze_screenshot(
                    image_bytes,
                    mime_type
                )

            if ai_result:
                st.subheader("🤖 AI Analysis Result")
                st.markdown(ai_result)

    except Exception as e:
        st.error(f"Image error: {e}")

# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "HAMID AI TRADING PRO | Educational analysis only | "
    "No guaranteed trading signals"
)
