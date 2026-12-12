import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, datetime
from gtts import gTTS
from io import BytesIO
from db import init_db, add_word, get_words, update_word, delete_word, record_review, get_stats, get_weekly_progress, get_due_words, set_daily_goal, get_daily_goal, mark_daily_activity, get_setting, set_setting
from ai import generate_word_content

st.set_page_config(page_title="VocaBoost", page_icon="📚", layout="wide")

init_db()

# Beginner course word bank: three new words per lesson day, followed by revision.
COURSE_WORDS = {
    "English": [
        ("greet","to welcome someone","Daily life"),("kind","friendly and caring","Personality"),("brave","ready to face difficulty","Personality"),
        ("curious","eager to learn or know","Personality"),("calm","peaceful and relaxed","Feelings"),("honest","truthful","Personality"),
        ("notice","to see or become aware of","Daily life"),("improve","to make something better","Learning"),("prepare","to get ready","Daily life"),
        ("achieve","to successfully reach a goal","Learning"),("confident","believing in yourself","Personality"),("describe","to explain what something is like","Communication"),
        ("journey","a trip from one place to another","Daily life"),("discover","to find something new","Learning"),("patient","able to wait calmly","Personality")
    ],
    "Hindi": [
        ("नमस्ते","hello; a polite greeting","Daily life"),("धन्यवाद","thank you","Daily life"),("कृपया","please","Daily life"),
        ("दोस्त","friend","People"),("परिवार","family","People"),("पानी","water","Things"),
        ("खुशी","happiness","Feelings"),("सुंदर","beautiful","Description"),("अच्छा","good","Description"),
        ("किताब","book","Things"),("विद्यालय","school","Places"),("समय","time","Daily life"),
        ("सीखना","to learn","Actions"),("बोलना","to speak","Actions"),("मदद","help","Daily life")
    ],
    "Telugu": [
        ("నమస్కారం","hello; a polite greeting","Daily life"),("ధన్యవాదాలు","thank you","Daily life"),("దయచేసి","please","Daily life"),
        ("స్నేహితుడు","friend","People"),("కుటుంబం","family","People"),("నీరు","water","Things"),
        ("ఆనందం","happiness","Feelings"),("అందమైన","beautiful","Description"),("మంచి","good","Description"),
        ("పుస్తకం","book","Things"),("పాఠశాల","school","Places"),("సమయం","time","Daily life"),
        ("నేర్చుకోవడం","to learn","Actions"),("మాట్లాడటం","to speak","Actions"),("సహాయం","help","Daily life")
    ]
}

def show_onboarding():
    st.markdown("<div class='hero'><h1>Welcome to VocaBoost! 🦉</h1><p>Choose a language. We'll prepare a small lesson for you every day.</p></div>", unsafe_allow_html=True)
    st.markdown("### 🌍 Which language do you want to learn?")
    with st.form("course_setup"):
        language = st.selectbox("Choose your learning language", ["English", "Hindi", "Telugu"])
        level = st.selectbox("Your current level", ["Beginner", "I know a little", "Intermediate"])
        duration = st.selectbox("How long do you want to learn?", [7, 14, 30], format_func=lambda x: f"{x} days")
        daily = st.selectbox("Daily practice goal", [5, 10, 15], index=0, format_func=lambda x: f"{x} minutes")
        start = st.form_submit_button("🚀 Create my learning plan", type="primary", use_container_width=True)
    if start:
        set_setting("course_languages", __import__("json").dumps([language]))
        set_setting(f"course_{language}_level", level)
        set_setting(f"course_{language}_duration", duration)
        set_setting(f"course_{language}_daily_minutes", daily)
        set_setting(f"course_{language}_start_date", date.today().isoformat())
        set_setting("course_language", language)
        set_setting("course_setup_done", "yes")
        # Add the beginner course vocabulary automatically. It is saved only once.
        existing = {(w["word"], w["language"]) for w in get_words()}
        for word, meaning, category in COURSE_WORDS[language]:
            if (word, language) not in existing:
                add_word(word, meaning, language, category, "", "", "", "")
        st.success("Your learning plan is ready!")
        st.rerun()

if get_setting("course_setup_done") != "yes":
    show_onboarding()
    st.stop()

import json
course_languages = json.loads(get_setting("course_languages", "[]"))
if not course_languages:
    # Upgrade older single-language installations without losing saved words.
    old_language = get_setting("course_language", "English")
    course_languages = [old_language]
    set_setting("course_languages", json.dumps(course_languages))
    set_setting(f"course_{old_language}_duration", get_setting("course_duration", "7"))
    set_setting(f"course_{old_language}_start_date", get_setting("course_start_date", date.today().isoformat()))
course_language = get_setting("course_language", course_languages[0])
if course_language not in course_languages:
    course_language = course_languages[0]
    set_setting("course_language", course_language)
course_language = st.sidebar.selectbox("🌍 Switch learning language", course_languages, index=course_languages.index(course_language), key="language_switch") if False else course_language
# Sidebar is rendered below; use a stable key so switching keeps each course's data.
course_duration = int(get_setting(f"course_{course_language}_duration", "7"))
course_start = date.fromisoformat(get_setting(f"course_{course_language}_start_date", date.today().isoformat()))
course_day = min((date.today() - course_start).days + 1, course_duration)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800;900&display=swap');
:root { color-scheme: light; }
html, body, [class*="css"] { font-family: 'Nunito', sans-serif; }
.stApp { background: #f7fdf8; color: #263b31; }
section[data-testid="stSidebar"] { background: #e9f8ed; border-right: 1px solid #d7efdd; }
section[data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
.block-container { padding-top: 1.8rem; max-width: 1180px; }
.voca-brand { color: #239b56; font-size: 2rem; font-weight: 900; letter-spacing: -1px; }
.voca-tag { color: #668274; font-size: .9rem; margin-top: -8px; }
.hero { background: linear-gradient(115deg,#dff7e6,#f0fff3); border: 1px solid #c8ebd1;
        padding: 28px 30px; border-radius: 24px; margin-bottom: 22px; }
.hero h1 { color: #176b3a; font-size: 2.1rem; font-weight: 900; margin: 0; }
.hero p { color: #4d705b; font-size: 1.05rem; margin: 7px 0 0; }
div[data-testid="stMetric"] { background: white; border: 1px solid #dcefe1; padding: 17px; border-radius: 18px; box-shadow: 0 3px 12px #1d6b3510; }
div[data-testid="stMetric"] label { color: #668274 !important; font-weight: 700; }
div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #218b4b; font-weight: 900; }
div.stButton > button, div.stFormSubmitButton > button { border-radius: 14px; border: 1px solid #b9e3c5; font-weight: 800; min-height: 2.7rem; }
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] { background: #58cc6b; color: white; border: 0; }
div.stButton > button:hover { border-color: #58cc6b; color: #176b3a; }
div[data-testid="stProgressBar"] > div > div { background: #58cc6b; border-radius: 99px; }
div[data-testid="stExpander"] { background: white; border: 1px solid #dcefe1; border-radius: 16px; }
.stTabs [data-baseweb="tab"] { font-weight: 800; }
.small-muted { color: #668274; }
.section-heading { color: #236b40; font-size: 1.35rem; font-weight: 900; }
.lesson-card { background: white; border: 1px solid #dcefe1; border-radius: 18px; padding: 18px; min-height: 135px; }
.lesson-icon { font-size: 1.8rem; }
.lesson-title { color: #245d39; font-size: 1.05rem; font-weight: 900; }
.lesson-note { color: #6b8273; font-size: .9rem; }
</style>
""", unsafe_allow_html=True)

st.sidebar.markdown("<div class='voca-brand'>🦉 VocaBoost</div><p class='voca-tag'>Your daily language coach</p>", unsafe_allow_html=True)
selected_language = st.sidebar.selectbox("🌍 Switch learning language", course_languages, index=course_languages.index(course_language), key="language_switch")
if selected_language != course_language:
    set_setting("course_language", selected_language)
    st.session_state.pop("quiz_word", None)
    st.session_state.pop("quiz_feedback", None)
    st.rerun()
st.sidebar.success(f"Learning: {course_language}")
st.sidebar.caption(f"Day {course_day} of {course_duration}")
page = st.sidebar.radio("YOUR LEARNING SPACE", ["🏡 Today’s lesson", "🎯 Practice", "📚 My words", "🏆 Progress", "➕ Add language", "⚙️ Course settings"])
st.sidebar.divider()
goal = st.sidebar.number_input("🎯 Daily word goal", min_value=1, max_value=50, value=get_daily_goal(course_language), step=1)
if st.sidebar.button("Save daily goal", use_container_width=True):
    set_daily_goal(int(goal), course_language)
    st.sidebar.success("Daily goal saved!")


def speak_button(word, lang):
    lang_map = {"English":"en", "Telugu":"te", "Hindi":"hi"}
    code = lang_map.get(lang, "en")
    try:
        audio = BytesIO()
        gTTS(text=word, lang=code).write_to_fp(audio)
        st.audio(audio.getvalue(), format="audio/mp3")
    except Exception as e:
        st.warning(f"Pronunciation is unavailable right now: {e}")

def dashboard():
    stats = get_stats(course_language)
    today_words = COURSE_WORDS[course_language][((course_day - 1) * 3):((course_day - 1) * 3 + 3)] if course_day <= 5 else []
    st.markdown(f"""
    <div class="hero">
      <h1>Day {course_day}: Your daily lesson 🌱</h1>
      <p>You're learning <b>{course_language}</b>. A little practice every day makes a big difference!</p>
    </div>
    """, unsafe_allow_html=True)
    a,b,c = st.columns(3)
    a.metric("📅 Course day", f"{course_day}/{course_duration}")
    b.metric("🔥 Current streak", f'{stats["streak"]} days')
    c.metric("📚 Words in your course", len(COURSE_WORDS[course_language]))
    st.progress(course_day / course_duration)
    st.markdown("### 📖 Today's new words")
    if today_words:
        for word, meaning, category in today_words:
            with st.container(border=True):
                x,y=st.columns([2,1])
                x.markdown(f"#### {word}")
                x.write(meaning)
                x.caption(category)
                y.write("🌟 New word")
        st.caption("Read each word aloud, learn its meaning, then practise below.")
    else:
        st.success("Today's focus is revision. Review words from your earlier lessons.")
    if st.button("🎯 Start today's practice", type="primary", use_container_width=True):
        st.session_state["start_practice"] = True
        st.rerun()
    st.markdown("### 🗓️ Your course plan")
    st.write(f"Your selected plan is **{course_duration} days**, with about **{get_setting('course_daily_minutes','5')} minutes** of practice each day.")
    st.write("Days 1–5: learn three new words each day. Remaining days: revise, practise and strengthen your memory.")
    st.markdown("### 📈 Your learning progress")
    df=get_weekly_progress(course_language)
    if not df.empty:
        fig=px.bar(df,x="day",y="words",color_discrete_sequence=["#58cc6b"],labels={"day":"Day","words":"Words learned"})
        fig.update_layout(plot_bgcolor="white",paper_bgcolor="#f7fdf8",margin=dict(l=10,r=10,t=10,b=10),font_color="#456653")
        st.plotly_chart(fig,use_container_width=True)


def add_page():
    st.markdown("<div class=\"section-heading\">➕ Add a new word</div>", unsafe_allow_html=True)
    with st.form("add_word_form"):
        word = st.text_input("Word *")
        meaning = st.text_area("Meaning *", placeholder="Write a simple meaning...")
        c1,c2 = st.columns(2)
        language = c1.selectbox("Language", ["English","Telugu","Hindi","Other"])
        category = c2.text_input("Category", placeholder="e.g. Daily use, Science, Emotions")
        submitted = st.form_submit_button("Save word", type="primary")
    if submitted:
        if not word.strip() or not meaning.strip():
            st.error("Please enter both a word and its meaning.")
        elif any(x["word"].lower() == word.strip().lower() and x["language"] == language for x in get_words()):
            st.warning("That word is already saved for this language.")
        else:
            add_word(word.strip(), meaning.strip(), language, category.strip() or "General", "", "", "", "")
            st.success("Word saved! You can generate AI examples below.")
            st.session_state["last_added"] = word.strip()
    target = st.session_state.get("last_added")
    if target:
        st.divider()
        st.subheader(f"AI learning help for: {target}")
        saved = next((x for x in get_words() if x["word"] == target), None)
        if saved and st.button("✨ Generate examples and memory tip"):
            with st.spinner("Asking Gemini..."):
                result = generate_word_content(saved["word"], saved["meaning"], saved["language"])
            if result.get("error"):
                st.error(result["error"])
            else:
                update_word(saved["id"], examples=result["examples"], memory_tip=result["memory_tip"], synonyms=result["synonyms"], antonyms=result["antonyms"])
                st.success("AI content saved!")
                st.rerun()
        if saved and saved.get("examples"):
            st.markdown("**Example sentences**")
            st.write(saved["examples"])
            st.markdown("**Memory tip**")
            st.write(saved["memory_tip"])

def quiz_page():
    st.markdown("<div class=\"section-heading\">🎯 Practice time</div>", unsafe_allow_html=True)
    due = get_due_words(course_language)
    all_words = [w for w in get_words() if w["language"] == course_language]
    pool = due if due else all_words
    if len(pool) < 2:
        st.info("Add at least two words to start a multiple-choice quiz.")
        return
    if "quiz_word" not in st.session_state or st.button("Next question"):
        import random
        st.session_state.quiz_word = random.choice(pool)
        st.session_state.quiz_feedback = None
    q = st.session_state.quiz_word
    others = [x for x in all_words if x["id"] != q["id"]]
    import random
    options = [q["meaning"]] + [x["meaning"] for x in random.sample(others, min(3,len(others)))]
    random.shuffle(options)
    st.markdown(f"### What is the meaning of **{q['word']}**?")
    answer = st.radio("Choose the correct meaning:", options, key=f"answer_{q['id']}_{st.session_state.get('quiz_round',0)}")
    if st.button("Check answer", type="primary"):
        correct = answer == q["meaning"]
        record_review(q["id"], correct)
        st.session_state.quiz_feedback = correct
        st.session_state.quiz_round = st.session_state.get("quiz_round",0)+1
    if st.session_state.get("quiz_feedback") is True:
        st.success("Correct! Great work.")
        if q.get("memory_tip"): st.caption("Memory tip: " + q["memory_tip"])
    elif st.session_state.get("quiz_feedback") is False:
        st.error("Not quite. The correct meaning is: " + q["meaning"])
        st.caption("This word will return sooner for revision.")

def vocabulary_page():
    st.markdown("<div class=\"section-heading\">📚 My words</div>", unsafe_allow_html=True)
    words = get_words()
    if not words:
        st.info("No words yet. Add your first word.")
        return
    search = st.text_input("Search words")
    langs = ["All"] + sorted(set(w["language"] for w in words))
    cats = ["All"] + sorted(set(w["category"] for w in words))
    c1,c2 = st.columns(2)
    lang_filter = c1.selectbox("Language filter", langs)
    cat_filter = c2.selectbox("Category filter", cats)
    filtered = [w for w in words if search.lower() in (w["word"]+" "+w["meaning"]).lower() and (lang_filter=="All" or w["language"]==lang_filter) and (cat_filter=="All" or w["category"]==cat_filter)]
    for w in filtered:
        with st.expander(f"{w['word']} · {w['language']} · {w['category']}"):
            st.write("**Meaning:**",w["meaning"])
            if w.get("examples"): st.write("**Examples:**",w["examples"])
            if w.get("memory_tip"): st.write("**Memory tip:**",w["memory_tip"])
            if w.get("synonyms"): st.write("**Synonyms:**",w["synonyms"])
            if w.get("antonyms"): st.write("**Antonyms:**",w["antonyms"])
            speak_button(w["word"],w["language"])
            with st.form(f"edit_{w['id']}"):
                new_meaning = st.text_area("Edit meaning", value=w["meaning"])
                new_category = st.text_input("Edit category", value=w["category"])
                save = st.form_submit_button("Save changes")
            if save:
                update_word(w["id"], meaning=new_meaning, category=new_category)
                st.success("Updated.")
                st.rerun()
            if st.button("Delete word", key=f"del_{w['id']}"):
                delete_word(w["id"])
                st.rerun()

def add_language_page():
    st.markdown("<div class='section-heading'>➕ Add another language</div>", unsafe_allow_html=True)
    available = [language for language in COURSE_WORDS if language not in course_languages]
    if not available:
        st.success("You have added all currently available languages!")
        return
    st.write("Add another course. Your existing courses and progress will stay saved separately.")
    with st.form("add_language_form"):
        language = st.selectbox("Choose another language", available)
        level = st.selectbox("Your level", ["Beginner", "I know a little", "Intermediate"])
        duration = st.selectbox("Course length", [7, 14, 30], format_func=lambda x: f"{x} days")
        daily = st.selectbox("Daily practice goal", [5, 10, 15], format_func=lambda x: f"{x} minutes")
        submitted = st.form_submit_button("Add this language", type="primary")
    if submitted:
        updated = course_languages + [language]
        set_setting("course_languages", json.dumps(updated))
        set_setting(f"course_{language}_level", level)
        set_setting(f"course_{language}_duration", duration)
        set_setting(f"course_{language}_daily_minutes", daily)
        set_setting(f"course_{language}_start_date", date.today().isoformat())
        existing = {(w["word"], w["language"]) for w in get_words()}
        for word, meaning, category in COURSE_WORDS[language]:
            if (word, language) not in existing:
                add_word(word, meaning, language, category, "", "", "", "")
        set_setting("course_language", language)
        st.success(f"{language} course added! Your other language progress is safe.")
        st.rerun()

def change_course_page():
    st.markdown("<div class='section-heading'>⚙️ Course settings</div>", unsafe_allow_html=True)
    st.write(f"Current course: **{course_language}**, **{course_duration} days**.")
    with st.form("course_settings"):
        duration = st.selectbox("Course length", [7, 14, 30], index=[7, 14, 30].index(course_duration), format_func=lambda x: f"{x} days")
        daily = st.selectbox("Daily practice goal", [5, 10, 15], index=[5, 10, 15].index(int(get_setting(f"course_{course_language}_daily_minutes", "5"))), format_func=lambda x: f"{x} minutes")
        submitted = st.form_submit_button("Save settings", type="primary")
    if submitted:
        set_setting(f"course_{course_language}_duration", duration)
        set_setting(f"course_{course_language}_daily_minutes", daily)
        st.success("Course settings saved. Your vocabulary and quiz progress are unchanged.")
        st.rerun()

def progress_page():
    st.markdown("<div class=\"section-heading\">🏆 Your progress</div>", unsafe_allow_html=True)
    stats = get_stats(course_language)
    c1,c2,c3 = st.columns(3)
    c1.metric("Correct answers",stats["correct"])
    c2.metric("Incorrect answers",stats["incorrect"])
    c3.metric("Mastered words",stats["mastered"])
    df = get_weekly_progress(course_language)
    if not df.empty:
        fig = px.line(df,x="day",y="words",markers=True,color_discrete_sequence=["#8060c8"])
        st.plotly_chart(fig,use_container_width=True)
    st.caption("A word is marked as mastered after five correct reviews in a row.")

if page == "🏡 Today’s lesson": dashboard()
elif page == "🎯 Practice": quiz_page()
elif page == "📚 My words": vocabulary_page()
elif page == "➕ Add language": add_language_page()
elif page == "⚙️ Course settings": change_course_page()
else: progress_page()
