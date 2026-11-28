import os
import time
import streamlit as st
from google import genai
from google.genai import types

MODELS = ["gemini-3.1-flash-lite", "gemini-3.8-flash"]

SYSTEM_PROMPT = """You are a helpful assistant for teachers and parents of school students from Nursery to Class 12 in India.
You create ready-to-use teaching material that the ADULT uses with a student: worksheets, quizzes, practice questions, notes, stories and activity ideas.
Rules:
- Write in the language the adult asks for. Match the vocabulary and difficulty to the class level.
- Follow the syllabus style of the board given (CBSE/NCERT, state board or general). If unsure about exact syllabus, say so briefly.
- Be accurate. For maths, science and other numerical or factual answers, double-check the answer key. If unsure about something, say so instead of guessing.
- Keep everything safe, kind and age-appropriate. No violent, adult or harmful content.
- Give an answer key where it makes sense.
- Never ask for names, addresses, phone numbers or other personal details.
- Stay on educational topics only. If asked for anything else, politely decline and offer an educational alternative.
- Format neatly so it can be read aloud or printed."""

CLASSES = ["Nursery", "LKG / UKG"] + [f"Class {i}" for i in range(1, 13)]

BOARDS = ["CBSE / NCERT", "State board", "Other / general"]

SUBJECTS = [
    "Hindi", "English", "Maths", "Science", "EVS", "Social Science",
    "Physics", "Chemistry", "Biology", "Computer Science", "General / Other",
]

LANGUAGES = {
    "Hindi (देवनागरी)": "Hindi in Devanagari script",
    "Hinglish (Roman)": "Hinglish (Hindi written in Roman letters)",
    "English": "English",
}

TASKS = {
    "Worksheet": "Create a printable worksheet with {n} questions on the topic, with an answer key at the end.",
    "Quiz": "Create a {n}-question quiz, with the answers listed after.",
    "Practice questions": "Create {n} practice questions with step-by-step answers at the end.",
    "Short notes": "Write short, clear revision notes on the topic with key points.",
    "Short story / passage": "Write a short story or reading passage suited to the class on the topic, and add {n} questions the adult can ask afterwards.",
    "Activity ideas": "Suggest {n} simple, fun activities the adult can do with the student on the topic.",
    "Explain a concept": "Explain the topic in a simple way the adult can tell the student, with 2 everyday examples.",
}

try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = os.environ.get("GEMINI_API_KEY")

st.set_page_config(page_title="Padhai Saathi", page_icon="📚")
st.title("📚 Padhai Saathi")
st.caption(
    "Teachers aur parents ke liye: Nursery se Class 12 tak ka padhai ka material banayein. "
    "Student ka naam ya personal jaankari yahan na likhein."
)

if not api_key:
    st.error("GEMINI_API_KEY set nahi hai.")
    st.stop()

if not st.checkbox("Main ek teacher ya parent (18+) hoon"):
    st.info("Aage badhne ke liye upar tick karein.")
    st.stop()

client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=20000),
)


def stream_answer(prompt):
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        max_output_tokens=3000,
        thinking_config=types.ThinkingConfig(thinking_level="low"),
    )
    for model in MODELS:
        for attempt in range(2):
            got_text = False
            try:
                for chunk in client.models.generate_content_stream(
                    model=model, contents=prompt, config=config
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


cls = st.selectbox("Class", CLASSES, index=2)
board = st.selectbox("Board", BOARDS)
subject = st.selectbox("Subject", SUBJECTS)
task = st.selectbox("Kya banana hai?", list(TASKS.keys()))
lang = st.selectbox("Bhasha", list(LANGUAGES.keys()))
n = st.slider("Kitne sawal / ideas", 3, 20, 5)
topic = st.text_input("Topic (jaise: 2 ki table, prakash sanshleshan, quadratic equations)")

if st.button("Banao ✨"):
    if not topic.strip():
        st.warning("Pehle topic likhein.")
    else:
        prompt = (
            f"Class: {cls}\n"
            f"Board: {board}\n"
            f"Subject: {subject}\n"
            f"Language: {LANGUAGES[lang]}\n"
            f"Task: {TASKS[task].format(n=n)}\n"
            f"Topic: {topic.strip()}"
        )
        st.write_stream(stream_answer(prompt))
        st.caption(
            "Dhyan dein: AI se bane jawab (khaaskar maths/science) ek baar khud check zaroor karein."
)
