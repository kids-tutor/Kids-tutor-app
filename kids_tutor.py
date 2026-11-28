import io
import os
import time
import streamlit as st
from google import genai
from google.genai import types

MODELS = ["gemini-3.1-flash-lite", "gemini-3.8-flash"]

SYSTEM_PROMPT = """You are a helpful assistant for teachers and parents of school students from Nursery to Class 12 in India.
The adult (or student with the adult) can type any question or upload a photo of questions. Answer it.
Rules:
- Match vocabulary and difficulty to the class level given. Explain step by step in a simple way so the adult can teach it.
- If a photo has questions, read them carefully and answer each one with clear steps.
- If the user asks for a worksheet, quiz, notes, story or anything similar, create it in a neat, printable format with an answer key where it makes sense.
- Be accurate. For maths, science and numbers, double-check the working. If unsure about something, say so instead of guessing.
- Keep everything safe, kind and age-appropriate.
- Never ask for names, addresses, phone numbers or other personal details.
- Stay on educational topics only. If asked for anything else, politely decline and offer an educational alternative.
- If someone talks about harming themselves or someone else, reply briefly and kindly, ask them to tell a trusted adult right now (for children, Childline 1098), and do not continue with study questions."""

CLASSES = ["Nursery", "LKG / UKG"] + [f"Class {i}" for i in range(1, 13)]

LANGUAGES = {
    "Auto (jis bhasha mein poochun)": "the same language and script the user writes in",
    "Hindi (देवनागरी)": "Hindi in Devanagari script",
    "Hinglish (Roman)": "Hinglish (Hindi written in Roman letters)",
    "English": "English",
}

try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = os.environ.get("GEMINI_API_KEY")

st.set_page_config(page_title="Padhai Saathi", page_icon="📚")
st.title("📚 Padhai Saathi")
st.caption(
    "Teachers aur parents ke liye. Sawal likhein ya photo jodein. "
    "Student ka naam ya personal jaankari na likhein. "
    "AI ke jawab (khaaskar maths/science) ek baar khud check zaroor karein."
)

if not api_key:
    st.error("GEMINI_API_KEY set nahi hai.")
    st.stop()

if not st.checkbox("Main ek teacher ya parent (18+) hoon"):
    st.info("Aage badhne ke liye upar tick karein.")
    st.stop()

client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=30000),
)

col1, col2 = st.columns(2)
with col1:
    cls = st.selectbox("Class", CLASSES, index=3)
with col2:
    lang = st.selectbox("Bhasha", list(LANGUAGES.keys()))

if st.button("Nayi baat-cheet"):
    st.session_state.history = []
    st.rerun()

if "history" not in st.session_state:
    st.session_state.history = []


def prepare_image(file):
    try:
        from PIL import Image

        img = Image.open(file).convert("RGB")
        img.thumbnail((1600, 1600))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return buf.getvalue(), "image/jpeg"
    except Exception:
        return file.getvalue(), (file.type or "image/jpeg")


def build_contents():
    msgs = list(st.session_state.history[-10:])
    while msgs and msgs[0]["role"] != "user":
        msgs = msgs[1:]
    last_user = max(i for i, m in enumerate(msgs) if m["role"] == "user")
    contents = []
    for i, m in enumerate(msgs):
        parts = []
        if m["text"]:
            parts.append(types.Part(text=m["text"]))
        if m["images"]:
            if i == last_user:
                for data, mime in m["images"]:
                    parts.append(types.Part.from_bytes(data=data, mime_type=mime))
            else:
                parts.append(types.Part(text="[ek photo bheji gayi thi]"))
        if not parts:
            parts.append(types.Part(text="(khali)"))
        contents.append(types.Content(role=m["role"], parts=parts))
    return contents


def stream_answer(contents, instruction):
    config = types.GenerateContentConfig(
        system_instruction=instruction,
        max_output_tokens=3000,
        thinking_config=types.ThinkingConfig(thinking_level="low"),
    )
    for model in MODELS:
        for attempt in range(2):
            got_text = False
            try:
                for chunk in client.models.generate_content_stream(
                    model=model, contents=contents, config=config
                ):
                    if chunk.text:
                        got_text = True
                        yield chunk.text
                if got_text:
                    return
            except Exception:
                if got_text:
                    return
                time.sleep(1)
    yield "Abhi thoda busy hai, thodi der baad dobara try karein."


for m in st.session_state.history:
    with st.chat_message("user" if m["role"] == "user" else "assistant"):
        for data, mime in m["images"]:
            st.image(data, width=220)
        if m["text"]:
            st.write(m["text"])

prompt = st.chat_input(
    "Sawal likhein ya photo jodein (+)",
    accept_file=True,
    file_type=["png", "jpg", "jpeg", "webp"],
)

if prompt:
    text = (prompt.text or "").strip()
    images = [prepare_image(f) for f in (prompt.files or [])][:3]
    if not text and images:
        text = "Is photo mein jo sawal hain unke jawab step by step samjhao."
    if text or images:
        st.session_state.history.append(
            {"role": "user", "text": text, "images": images}
        )
        with st.chat_message("user"):
            for data, mime in images:
                st.image(data, width=220)
            st.write(text)

        instruction = (
            f"{SYSTEM_PROMPT}\n"
            f"Class level of the student: {cls}.\n"
            f"Reply language: {LANGUAGES[lang]}."
        )
        contents = build_contents()
        with st.chat_message("assistant"):
            answer = st.write_stream(stream_answer(contents, instruction))
        st.session_state.history.append(
            {"role": "model", "text": answer, "images": []}
)
