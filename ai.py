import streamlit as st
import json

def generate_word_content(word, meaning, language):
    """Generate study material with Gemini. Returns a friendly error if no key/network is available."""
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
        if not api_key:
            return {"error":"Gemini API key is missing. Add GEMINI_API_KEY to .streamlit/secrets.toml."}
        from google import genai
        client = genai.Client(api_key=api_key)
        prompt = f"""For the vocabulary word {word!r} in {language}, meaning: {meaning!r}.
Return ONLY valid JSON with keys: examples (two short example sentences as one string separated by newline),
memory_tip (one easy memory tip), synonyms (comma-separated string), antonyms (comma-separated string).
Use simple language suitable for a student. If an item is not applicable, use an empty string."""
        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        text = response.text.strip()
        if text.startswith("```"):
            text = text.split("\n",1)[1].rsplit("```",1)[0]
        data = json.loads(text)
        return {k:str(data.get(k,"")) for k in ["examples","memory_tip","synonyms","antonyms"]}
    except Exception as e:
        return {"error":f"Gemini could not generate content: {e}"}
