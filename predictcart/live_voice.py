"""Live browser speech recognition for the Streamlit demonstration."""

from __future__ import annotations

import streamlit as st


_HTML = """
<div class="voice-shell">
  <div class="voice-actions">
    <button id="start" type="button">Start speaking</button>
    <button id="stop" type="button" disabled>Stop</button>
    <span id="status" aria-live="polite">Ready</span>
  </div>
  <div id="transcript" aria-live="polite">Your live transcript will appear here.</div>
  <div id="error" role="alert"></div>
</div>
"""

_CSS = """
.voice-shell { display: grid; gap: 0.65rem; font-family: inherit; }
.voice-actions { display: flex; align-items: center; gap: 0.55rem; flex-wrap: wrap; }
button { border: 1px solid color-mix(in srgb, var(--st-text-color) 25%, transparent); border-radius: 0.5rem; padding: 0.45rem 0.8rem; background: var(--st-background-color); color: var(--st-text-color); font: inherit; }
#start { background: var(--st-primary-color); color: white; border-color: var(--st-primary-color); }
button:disabled { opacity: 0.5; }
#status { font-size: 0.9rem; opacity: 0.8; }
#transcript { min-height: 2.5rem; padding: 0.65rem 0.75rem; border-radius: 0.5rem; background: color-mix(in srgb, var(--st-text-color) 7%, transparent); }
#error { color: #d32f2f; min-height: 1.2rem; }
"""

_JS = r"""
export default function(component) {
  const { parentElement, setStateValue, data, key } = component;
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const startButton = parentElement.querySelector('#start');
  const stopButton = parentElement.querySelector('#stop');
  const status = parentElement.querySelector('#status');
  const transcriptBox = parentElement.querySelector('#transcript');
  const errorBox = parentElement.querySelector('#error');

  window.__predictCartVoice = window.__predictCartVoice || {};
  const store = window.__predictCartVoice[key] || {
    recognition: null,
    committed: '',
    interim: '',
    listening: false,
    sequence: 0,
  };
  window.__predictCartVoice[key] = store;
  store.setStateValue = setStateValue;

  const combinedTranscript = () => `${store.committed} ${store.interim}`.trim();
  const publish = (isFinal = false, error = '') => {
    store.sequence += 1;
    store.setStateValue('speech', {
      transcript: combinedTranscript(),
      stable_transcript: store.committed.trim(),
      listening: store.listening,
      is_final: isFinal,
      error,
      sequence: store.sequence,
    });
  };
  const render = () => {
    const current = combinedTranscript();
    transcriptBox.textContent = current || 'Your live transcript will appear here.';
    status.textContent = store.listening ? 'Listening and searching live…' : 'Ready';
    startButton.disabled = store.listening;
    stopButton.disabled = !store.listening;
  };

  if (!SpeechRecognition) {
    startButton.disabled = true;
    stopButton.disabled = true;
    errorBox.textContent = 'Live speech recognition needs Chrome or Edge. You can still type below.';
    return;
  }

  if (!store.recognition) {
    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.maxAlternatives = 5;
    store.recognition = recognition;

    recognition.onresult = (event) => {
      let newFinal = '';
      let newInterim = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const alternatives = Array.from(event.results[i]);
        const hints = (data.hints || []).map((hint) => hint.toLowerCase());
        const score = (alternative) => {
          const words = alternative.transcript.toLowerCase();
          const domainHits = hints.reduce((count, hint) => count + (words.includes(hint) ? 1 : 0), 0);
          return domainHits * 2 + (alternative.confidence || 0);
        };
        const best = alternatives.sort((a, b) => score(b) - score(a))[0];
        const phrase = best.transcript.trim();
        if (event.results[i].isFinal) newFinal += ` ${phrase}`;
        else newInterim += ` ${phrase}`;
      }
      if (newFinal.trim()) store.committed = `${store.committed} ${newFinal}`.trim();
      store.interim = newInterim.trim();
      render();
      publish(Boolean(newFinal.trim()));
    };

    recognition.onerror = (event) => {
      const message = event.error === 'not-allowed'
        ? 'Microphone access was blocked. Allow microphone access and try again.'
        : `Speech recognition error: ${event.error}`;
      errorBox.textContent = message;
      if (event.error !== 'no-speech') {
        store.listening = false;
        render();
        publish(true, message);
      }
    };

    recognition.onend = () => {
      if (store.listening) {
        try { recognition.start(); } catch (_) { /* already restarting */ }
      } else {
        store.interim = '';
        render();
        publish(true);
      }
    };
  }

  store.recognition.lang = data.language || 'en-IN';
  startButton.onclick = () => {
    errorBox.textContent = '';
    store.committed = '';
    store.interim = '';
    store.listening = true;
    render();
    publish(false);
    try { store.recognition.start(); }
    catch (_) { /* recognition was already starting */ }
  };
  stopButton.onclick = () => {
    store.listening = false;
    try { store.recognition.stop(); } catch (_) { /* already stopped */ }
    render();
  };

  render();
}
"""


_live_voice_component = st.components.v2.component(
    "predictcart_live_voice",
    html=_HTML,
    css=_CSS,
    js=_JS,
)


def live_voice_input(language: str = "en-IN", hints: list[str] | None = None):
    """Return continuously updated browser speech-recognition state."""
    return _live_voice_component(
        key="predictcart_live_voice_instance",
        data={"language": language, "hints": hints or []},
        default={
            "speech": {
                "transcript": "",
                "stable_transcript": "",
                "listening": False,
                "is_final": False,
                "error": "",
                "sequence": 0,
            }
        },
        on_speech_change=lambda: None,
    )
