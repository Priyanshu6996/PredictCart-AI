import csv
import hashlib
from dataclasses import asdict

import streamlit as st

from predictcart.agent import StreamingIntentAgent
from predictcart.voice import VoiceTranscriptionError, transcribe_wav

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
if "voice_digest" not in st.session_state:
    st.session_state.voice_digest = None

st.subheader("Shopper request")
left, right = st.columns([2, 1])
with left:
    recording = st.audio_input("Record your request", sample_rate=16000)
with right:
    language = st.selectbox(
        "Speech language",
        options=("en-IN", "hi-IN"),
        format_func=lambda code: "Indian English" if code == "en-IN" else "Hindi",
    )

if recording is not None:
    audio_bytes = recording.getvalue()
    digest = hashlib.sha256(audio_bytes).hexdigest()
    if digest != st.session_state.voice_digest:
        try:
            with st.spinner("Transcribing your request..."):
                st.session_state.request_text = transcribe_wav(audio_bytes, language)
            st.session_state.voice_digest = digest
            st.success(f'Transcript: "{st.session_state.request_text}"')
        except VoiceTranscriptionError as exc:
            st.error(str(exc))

st.caption("Voice recordings are sent to Google Speech Recognition for transcription. You can type instead.")
text = st.text_input("Type or edit the transcript", key="request_text")
if text:
    agent = StreamingIntentAgent(catalogue)
    events = [agent.observe(word) for word in text.split()]
    final = agent.finish()
    st.subheader("Final verification")
    st.json({"verified": final.verified, "committed_early": final.committed, "reason": final.reason, "filters": final.filters.active(), "product": final.product})
    st.subheader("Word-by-word trace")
    st.dataframe([{**asdict(event), "filters": event.filters.active(), "preview": event.preview.get("name") if event.preview else None} for event in events], use_container_width=True)
