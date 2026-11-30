
st.divider()
st.header("📸 AI Screenshot Candle Analysis")

uploaded_image = st.file_uploader(
    "Quotex chart screenshot upload karein",
    type=["png", "jpg", "jpeg"]
)

if uploaded_image:
    from PIL import Image
    import numpy as np

    img = Image.open(uploaded_image).convert("RGB")
    st.image(img, caption="Uploaded Quotex Chart", use_container_width=True)

    st.info("Screenshot uploaded. Basic image check:")

    arr = np.array(img)
    red = np.sum(
        (arr[:, :, 0] > arr[:, :, 1] * 1.2) &
        (arr[:, :, 0] > arr[:, :, 2] * 1.2)
    )
    green = np.sum(
        (arr[:, :, 1] > arr[:, :, 0] * 1.2) &
        (arr[:, :, 1] > arr[:, :, 2] * 1.2)
    )

    if green > red * 1.2:
        signal = "BUY"
    elif red > green * 1.2:
        signal = "SELL"
    else:
        signal = "WAIT"

    st.subheader("📊 Preliminary Image Signal")
    st.warning("WAIT — This is not a reliable trading signal.")
    st.write("Image colour check:", signal)
    st.caption(
        "This is only a basic colour estimate, not AI candle recognition. "
        "Do not use it alone to trade."
    )
