import csv
from dataclasses import asdict

import streamlit as st

from predictcart.agent import StreamingIntentAgent

st.set_page_config(page_title="PredictCart AI", page_icon="🛒", layout="wide")
st.title("PredictCart AI")
st.caption("A conservative streaming agent for Anticipatory Commerce")

upload = st.sidebar.file_uploader("Official catalogue.csv", type="csv")
if upload is None:
    st.info("Upload the official catalogue.csv to run the demo. The official dev set is not bundled.")
    st.stop()

catalogue = list(csv.DictReader((line.decode("utf-8-sig") for line in upload.getvalue().splitlines())))
text = st.text_input("Shopper request", "black running shoes size 9 under 2000")
if text:
    agent = StreamingIntentAgent(catalogue)
    events = [agent.observe(word) for word in text.split()]
    final = agent.finish()
    st.subheader("Final verification")
    st.json({"verified": final.verified, "committed_early": final.committed, "reason": final.reason, "filters": final.filters.active(), "product": final.product})
    st.subheader("Word-by-word trace")
    st.dataframe([{**asdict(event), "filters": event.filters.active(), "preview": event.preview.get("name") if event.preview else None} for event in events], use_container_width=True)
