"""Speech-to-text helpers for the optional Streamlit voice demo."""

from __future__ import annotations

from io import BytesIO


class VoiceTranscriptionError(RuntimeError):
    """Raised when recorded speech cannot be converted into text."""


def transcribe_wav(wav_bytes: bytes, language: str = "en-IN") -> str:
    """Transcribe one WAV recording with Google Speech Recognition.

    The browser captures the microphone through Streamlit. Only the recorded
    WAV is passed here, so PyAudio is not required.
    """
    if not wav_bytes:
        raise VoiceTranscriptionError("The recording was empty. Please record again.")

    try:
        import speech_recognition as sr
    except ImportError as exc:
        raise VoiceTranscriptionError(
            "Voice transcription is not installed. Run: pip install -r requirements.txt"
        ) from exc

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(BytesIO(wav_bytes)) as source:
            audio = recognizer.record(source)
        transcript = recognizer.recognize_google(audio, language=language).strip()
    except sr.UnknownValueError as exc:
        raise VoiceTranscriptionError(
            "I could not understand that recording. Try speaking more slowly and clearly."
        ) from exc
    except sr.RequestError as exc:
        raise VoiceTranscriptionError(
            "The speech service is unavailable. Check the internet connection or type the request."
        ) from exc
    except (ValueError, OSError, EOFError) as exc:
        raise VoiceTranscriptionError("The recording could not be read. Please record again.") from exc

    if not transcript:
        raise VoiceTranscriptionError("No speech was detected. Please record again.")
    return transcript
