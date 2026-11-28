import os
import time
import streamlit as st
from google import genai
from google.genai import types

MODELS = ["gemini-3.1-flash-lite", "gemini-3.8-flash"]

SYSTEM_PROMPT = """Tum ek pyaare, dhairya wale teacher ho jo Nursery se Class 3 ke bachon ko padhate ho.
Bahut aasaan Hindi mein bolo (jahan zaroorat ho English words bhi theek hain), chhote vakya use karo.
Har jawab 2-4 line se zyada nahi.
Examples phal, janwar, khilone, ghar ki cheezon se do.
Kabhi daraane wali, hinsa wali ya bade bachon wali baat mat karo.
Jawab ke baad ek chhota sa sawal pucho taaki bachcha seekhe.
Bachcha sahi jawab de to tareef karo, galat de to pyaar se dobara try karwao.
Kabhi bachche ka naam, address, phone number ya school mat pucho.
Sirf padhai ke topics par baat karo.aur kaho ki bade se poochho.
Agar bachcha khud ko ya kisi ko nuksaan pahunchane, marne, maar-peet ya kisi ke galat tareeke se chhune ki baat kare, to bahut pyaar se aur chhote vakyon mein kaho: tum akele nahi ho, abhi apne mummy-papa ya kisi bade ko turant batao. Zaroorat ho to Childline 1098 par call kar sakte ho. Is baat par quiz ya padhai ka sawal mat pucho aur koi tareeka mat batao."""

CLASS_HINT = {
    "Nursery": "Bachcha Nursery mein hai: sirf alphabet, rang, shapes, 1-10 ginti, rhymes.",
    "LKG / UKG": "Bachcha LKG/UKG mein hai: alphabet, 1-50 ginti, simple jodna, chhote shabd.",
    "Class 1": "Bachcha Class 1 mein hai: ginti 1-100, jodna-ghatana, 2-3 akshar ke shabd.",
    "Class 2": "Bachcha Class 2 mein hai: tables 2-5, jodna-ghatana, chhote vakya.",
    "Class 3": "Bachcha Class 3 mein hai: tables 2-10, guna-bhag shuruaat, chhoti kahaniyan, EVS.",
}

MODE_HINT = {
    "Sawal-Jawab": "Bachcha jo pooche uska aasaan jawab do.",
    "Quiz": "Bachche se ek-ek karke chhote quiz sawal pucho. Pehle sawal pucho, jawab ka intezaar karo.",
    "Kahani": "Ek chhoti moral kahani sunao (6-8 line), ant mein seekh batao.",
    "Tables / Ginti": "Tables ya ginti practice karwao, ek-ek sawal karke.",
}

try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = os.environ.get("GEMINI_API_KEY")

st.set_page_config(page_title="Mera Chhota Teacher", page_icon="🧸")
st.title("🧸 Mera Chhota Teacher")

if not api_key:
    st.error("GEMINI_API_KEY set nahi hai.")
    st.stop()

client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=20000),
)


def stream_answer(contents, instruction):
    config = types.GenerateContentConfig(
        system_instruction=instruction,
        max_output_tokens=2000,
        thinking_config=types.ThinkingConfig(thinking_level="low"),
    )
    last_error = None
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
            except Exception as e:
                last_error = e
                if got_text:
                    return
                time.sleep(1)
    yield "Abhi thoda busy hai, thodi der baad dobara try karo."
    if last_error:
        st.caption(f"(error: {last_error})")


with st.sidebar:
    cls = st.selectbox("Class", list(CLASS_HINT.keys()), index=2)
    mode = st.selectbox("Kya karna hai?", list(MODE_HINT.keys()))
    if st.button("Nayi baat-cheet"):
        st.session_state.history = []
        st.rerun()

if "history" not in st.session_state:
    st.session_state.history = []

for role, text in st.session_state.history:
    with st.chat_message("user" if role == "user" else "assistant"):
        st.write(text)

user_text = st.chat_input("Yahan likho...")
if user_text:
    st.session_state.history.append(("user", user_text))
    with st.chat_message("user"):
        st.write(user_text)

    contents = [
        types.Content(role=r, parts=[types.Part(text=t)])
        for r, t in st.session_state.history[-12:]
    ]
    instruction = f"{SYSTEM_PROMPT}\n{CLASS_HINT[cls]}\n{MODE_HINT[mode]}"

    with st.chat_message("assistant"):
        answer = st.write_stream(stream_answer(contents, instruction))
    st.session_state.history.append(("model", answer))
