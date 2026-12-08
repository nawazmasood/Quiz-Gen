import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("AI Quiz Generator")
st.caption("Powered by Groq + Streamlit")

# Get API key from environment (.env) or sidebar input
env_key = os.getenv("GROQ_API_KEY", "")
api_key = st.sidebar.text_input(
    "Groq API Key",
    value=env_key,
    type="password",
    help="Get a free API key from console.groq.com",
)
model_name = st.sidebar.selectbox(
    "Model",
    options=["llama-3.1-8b-instant", "llama-3.3-70b-versatile", "openai/gpt-oss-120b", "openai/gpt-oss-20b"],
    index=0,
)

if not api_key:
    st.info("Enter your `GROQ_API_KEY` in the sidebar or in a `.env` file to generate quizzes.")
    st.stop()

client = Groq(api_key=api_key)

with st.form("quiz_form"):
    topic = st.text_input("Quiz Topic", placeholder="e.g., C++ pointers, HTTP status codes, World War II")
    col1, col2 = st.columns(2)
    with col1:
        num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
    with col2:
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

    submitted = st.form_submit_button("Generate Quiz")


def generate_quiz(topic_text: str, count: int, level: str, model: str) -> list[dict]:
    system_prompt = (
        "You are a quiz generator. Return ONLY valid JSON matching this schema:\n"
        '{"questions": [{"question": "...", "options": ["A", "B", "C", "D"], '
        '"answer": "exact matching option string", "explanation": "brief reason"}]}\n'
        "Provide exactly 4 options per question."
    )
    user_prompt = f"Create a {level} multiple-choice quiz with {count} questions on: {topic_text}"

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.4,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content or "{}"
    data = json.loads(raw)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or malformed question list.")
    return questions


if submitted:
    if not topic.strip():
        st.warning("Please enter a quiz topic first.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                st.session_state["quiz"] = generate_quiz(
                    topic.strip(), num_questions, difficulty, model_name
                )
                st.session_state["submitted_answers"] = False
            except Exception as exc:
                st.error(f"Could not generate quiz: {exc}")

quiz = st.session_state.get("quiz")
if quiz:
    st.divider()
    user_picks: dict[int, str] = {}

    for idx, q in enumerate(quiz):
        st.subheader(f"Q{idx + 1}. {q['question']}")
        user_picks[idx] = st.radio(
            "Select an answer:",
            options=q["options"],
            key=f"q_{idx}",
            label_visibility="collapsed",
        )

    if st.button("Submit Answers", type="primary"):
        st.session_state["submitted_answers"] = True

    if st.session_state.get("submitted_answers"):
        score = 0
        st.divider()
        st.subheader("Results")
        for idx, q in enumerate(quiz):
            picked = user_picks.get(idx)
            correct = q["answer"]
            is_right = picked == correct
            if is_right:
                score += 1
                st.success(f"Q{idx + 1}: Correct ({correct})")
            else:
                st.error(f"Q{idx + 1}: Your answer: {picked} | Correct: {correct}")
            if q.get("explanation"):
                st.caption(f"Explanation: {q['explanation']}")

        st.metric("Final Score", f"{score} / {len(quiz)}")
