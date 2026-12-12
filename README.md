# VocaBoost

A beginner-friendly Streamlit vocabulary trainer with SQLite storage, Gemini-generated study help, quizzes, spaced revision, charts and pronunciation.

## 1. Requirements
- Python 3.10 or newer
- VS Code (optional)
- Internet connection for Gemini and gTTS features

## 2. Open the project
Extract `VocaBoost.zip`, then open the `VocaBoost` folder in VS Code.

## 3. Create a virtual environment

### Windows PowerShell
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```
If PowerShell blocks activation, use Command Prompt:
```bat
.venv\Scripts\activate.bat
```

## 4. Install packages
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 5. Configure Gemini (optional but needed for AI generation)
1. Open the `.streamlit` folder.
2. Copy `secrets.toml.example` and rename the copy to `secrets.toml`.
3. Put your Gemini API key between the quotes.
4. Never share or upload `secrets.toml`.

Without a Gemini key, the rest of the app still works; the AI button displays a helpful message.

## 6. Run the website
```bash
python -m streamlit run app.py
```
Streamlit will show a local address, usually `http://localhost:8501`. Open it in your browser.

## 7. Your data
Words and quiz history are stored locally in `vocaboost.db` (SQLite). Keep a backup of this file if you want to preserve your learning history.

## Features
- Add, edit, search, filter and delete words
- Gemini examples, memory tips, synonyms and antonyms
- Multiple-choice quiz
- Wrong answers become due again after one day; correct answers move through longer review intervals
- Daily goal, streak, progress chart and mastered-word count
- gTTS pronunciation playback for English, Hindi and Telugu

## Notes
- gTTS needs internet access and the language service must be available.
- The current quiz uses meaning-based multiple choice. Translation and matching quiz modes can be added later.
- The daily goal counts words newly added today. Reviews contribute to the streak and review statistics.
