import csv
from dataclasses import asdict

import streamlit as st

from predictcart.agent import StreamingIntentAgent
from predictcart.live_voice import live_voice_input

st.set_page_config(page_title="PredictCart AI", page_icon="🛒", layout="wide")
st.title("PredictCart AI")
st.caption("Speak or type a shopping request. The agent predicts filters word by word.")

upload = st.sidebar.file_uploader("Official catalogue.csv", type="csv")
if upload is None:
    st.info("Upload the official catalogue.csv to run the demo. The official dev set is not bundled.")
    st.stop()

catalogue = list(csv.DictReader((line.decode("utf-8-sig") for line in upload.getvalue().splitlines())))

if "request_text" not in st.session_state:
    st.session_state.request_text = "black running shoes size 9 under 2000"
if "live_transcript" not in st.session_state:
    st.session_state.live_transcript = ""

st.subheader("Shopper request")
language = st.selectbox(
    "Speech language",
    options=("en-IN", "hi-IN"),
    format_func=lambda code: "Indian English" if code == "en-IN" else "Hindi",
)
voice_result = live_voice_input(language)
speech = getattr(voice_result, "speech", None)
if speech and speech.get("transcript"):
    current_transcript = speech["transcript"].strip()
    if current_transcript != st.session_state.live_transcript:
        st.session_state.live_transcript = current_transcript
        st.session_state.request_text = current_transcript

st.caption("Live voice uses the browser's speech recognition. Interim words immediately update the search below; typing remains available.")
text = st.text_input("Type or edit the transcript", key="request_text")
if text:
    agent = StreamingIntentAgent(catalogue)
    events = [agent.observe(word) for word in text.split()]
    final = agent.finish()
    st.subheader("Final verification")
    st.json({"verified": final.verified, "committed_early": final.committed, "reason": final.reason, "filters": final.filters.active(), "product": final.product})
    st.subheader("Word-by-word trace")
    st.dataframe([{**asdict(event), "filters": event.filters.active(), "preview": event.preview.get("name") if event.preview else None} for event in events], use_container_width=True)
