import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).with_name("vocaboost.db")

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT, word TEXT NOT NULL, meaning TEXT NOT NULL,
            language TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'General',
            examples TEXT DEFAULT '', memory_tip TEXT DEFAULT '', synonyms TEXT DEFAULT '', antonyms TEXT DEFAULT '',
            interval_days INTEGER DEFAULT 0, due_date TEXT, streak_correct INTEGER DEFAULT 0,
            created_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT, word_id INTEGER, correct INTEGER, reviewed_at TEXT,
            FOREIGN KEY(word_id) REFERENCES words(id))""")
        con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        con.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('daily_goal','5')")

def rows(query, args=()):
    with connect() as con:
        return [dict(r) for r in con.execute(query,args).fetchall()]

def get_words():
    return rows("SELECT * FROM words ORDER BY created_at DESC")

def add_word(word, meaning, language, category, examples, memory_tip, synonyms, antonyms):
    with connect() as con:
        con.execute("""INSERT INTO words(word,meaning,language,category,examples,memory_tip,synonyms,antonyms,due_date,created_at)
        VALUES(?,?,?,?,?,?,?,?,?,?)""",(word,meaning,language,category,examples,memory_tip,synonyms,antonyms,date.today().isoformat(),datetime.now().isoformat()))

def update_word(word_id, **fields):
    allowed = {"meaning","category","examples","memory_tip","synonyms","antonyms"}
    fields = {k:v for k,v in fields.items() if k in allowed}
    if not fields: return
    sql = ", ".join(f"{k}=?" for k in fields)
    with connect() as con:
        con.execute(f"UPDATE words SET {sql} WHERE id=?",(*fields.values(),word_id))

def delete_word(word_id):
    with connect() as con:
        con.execute("DELETE FROM reviews WHERE word_id=?",(word_id,))
        con.execute("DELETE FROM words WHERE id=?",(word_id,))

def get_due_words(language=None):
    if language:
        return rows("SELECT * FROM words WHERE language=? AND (due_date IS NULL OR due_date<=?) ORDER BY due_date",(language,date.today().isoformat()))
    return rows("SELECT * FROM words WHERE due_date IS NULL OR due_date<=? ORDER BY due_date",(date.today().isoformat(),))

def record_review(word_id, correct):
    with connect() as con:
        w = con.execute("SELECT interval_days,streak_correct FROM words WHERE id=?",(word_id,)).fetchone()
        if not w: return
        if correct:
            streak = w["streak_correct"] + 1
            interval = [1,2,4,7,14,30][min(streak-1,5)]
        else:
            streak, interval = 0, 1
        due = (date.today()+timedelta(days=interval)).isoformat()
        con.execute("UPDATE words SET interval_days=?,streak_correct=?,due_date=? WHERE id=?",(interval,streak,due,word_id))
        con.execute("INSERT INTO reviews(word_id,correct,reviewed_at) VALUES(?,?,?)",(word_id,int(correct),datetime.now().isoformat()))
    mark_daily_activity()

def mark_daily_activity():
    # Reviews count toward today's goal; adding a word is tracked separately by creation date.
    pass

def set_daily_goal(goal, language=None):
    key = f"daily_goal_{language}" if language else "daily_goal"
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",(key,str(goal)))

def get_daily_goal(language=None):
    key = f"daily_goal_{language}" if language else "daily_goal"
    result = rows("SELECT value FROM settings WHERE key=?", (key,))
    return int(result[0]["value"]) if result else 5

def get_stats(language=None):
    today = date.today().isoformat()
    with connect() as con:
        if language:
            total = con.execute("SELECT COUNT(*) FROM words WHERE language=?",(language,)).fetchone()[0]
            today_count = con.execute("SELECT COUNT(*) FROM words WHERE language=? AND substr(created_at,1,10)=?",(language,today)).fetchone()[0]
            correct = con.execute("SELECT COUNT(*) FROM reviews r JOIN words w ON r.word_id=w.id WHERE w.language=? AND r.correct=1",(language,)).fetchone()[0]
            incorrect = con.execute("SELECT COUNT(*) FROM reviews r JOIN words w ON r.word_id=w.id WHERE w.language=? AND r.correct=0",(language,)).fetchone()[0]
            mastered = con.execute("SELECT COUNT(*) FROM words WHERE language=? AND streak_correct>=5",(language,)).fetchone()[0]
            activity = con.execute("SELECT DISTINCT substr(r.reviewed_at,1,10) d FROM reviews r JOIN words w ON r.word_id=w.id WHERE w.language=? UNION SELECT DISTINCT substr(created_at,1,10) d FROM words WHERE language=? ORDER BY d DESC",(language,language)).fetchall()
        else:
            total = con.execute("SELECT COUNT(*) FROM words").fetchone()[0]
            today_count = con.execute("SELECT COUNT(*) FROM words WHERE substr(created_at,1,10)=?",(today,)).fetchone()[0]
            correct = con.execute("SELECT COUNT(*) FROM reviews WHERE correct=1").fetchone()[0]
            incorrect = con.execute("SELECT COUNT(*) FROM reviews WHERE correct=0").fetchone()[0]
            mastered = con.execute("SELECT COUNT(*) FROM words WHERE streak_correct>=5").fetchone()[0]
            activity = con.execute("SELECT DISTINCT substr(reviewed_at,1,10) d FROM reviews UNION SELECT DISTINCT substr(created_at,1,10) d FROM words ORDER BY d DESC").fetchall()
    days = {r["d"] for r in activity}
    streak, cursor = 0, date.today()
    while cursor.isoformat() in days:
        streak += 1
        cursor -= timedelta(days=1)
    return dict(total=total,today_count=today_count,correct=correct,incorrect=incorrect,mastered=mastered,streak=streak)

def get_weekly_progress(language=None):
    start = date.today()-timedelta(days=6)
    data = []
    with connect() as con:
        for i in range(7):
            d = start+timedelta(days=i)
            if language:
                count = con.execute("SELECT COUNT(*) FROM reviews r JOIN words w ON r.word_id=w.id WHERE w.language=? AND substr(r.reviewed_at,1,10)=?",(language,d.isoformat())).fetchone()[0]
            else:
                count = con.execute("SELECT COUNT(*) FROM words WHERE substr(created_at,1,10)=?",(d.isoformat(),)).fetchone()[0]
            data.append({"day":d.strftime("%a"),"words":count})
    import pandas as pd
    return pd.DataFrame(data)


def get_setting(key, default=""):
    result = rows("SELECT value FROM settings WHERE key=?", (key,))
    return result[0]["value"] if result else default

def set_setting(key, value):
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, str(value)))
