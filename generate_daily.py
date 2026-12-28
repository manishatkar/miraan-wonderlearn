import json
import os
import random
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

API_KEY = os.environ["GEMINI_API_KEY"]

MODELS_TO_TRY = [
    "gemini-flash-latest",
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
]

# Load weekly focus (uses safe defaults if weekly_focus.json is missing)
focus = {
    "year1_focus": "General UK Year 1 curriculum",
    "year2_focus": "General UK Year 2 curriculum",
    "geography_focus": "World flags and capital cities",
}
if os.path.exists("weekly_focus.json"):
    with open("weekly_focus.json", "r", encoding="utf-8") as f:
        focus.update(json.load(f))

# Load previous day's word and flag so Gemini avoids repeating them
prev_word = None
prev_country = None
if os.path.exists("daily_questions.json"):
    try:
        with open("daily_questions.json", "r", encoding="utf-8") as f:
            prev_data = json.load(f)
        prev_word = prev_data.get("word_of_day", {}).get("word")
        prev_country = prev_data.get("flag_of_day", {}).get("country")
    except (json.JSONDecodeError, OSError):
        pass

avoid_lines = []
if prev_word:
    avoid_lines.append(f'- Do NOT reuse yesterday\'s word_of_day: "{prev_word}"')
if prev_country:
    avoid_lines.append(f'- Do NOT reuse yesterday\'s flag_of_day country: "{prev_country}"')
avoid_block = ("\nAVOID REPEATING YESTERDAY:\n" + "\n".join(avoid_lines) + "\n") if avoid_lines else ""

prompt = f"""
You are a friendly UK Primary School teacher for Year 1 and Year 2 (Key Stage 1).
Generate fresh, accurate, kid-friendly daily content aligned with the UK National Curriculum for a curious 6-year-old boy named Miraan.

THIS WEEK'S PRIORITY TOPICS:
- Year 1 focus: {focus['year1_focus']}
- Year 2 focus: {focus['year2_focus']}
- Geography (Flags & Capitals) focus: {focus['geography_focus']}
{avoid_block}
Return ONLY valid JSON (no markdown fences, no extra text) using this exact structure:
{{
  "date": "YYYY-MM-DD",
  "weekly_focus": {{
    "year1": "{focus['year1_focus']}",
    "year2": "{focus['year2_focus']}",
    "geography": "{focus['geography_focus']}"
  }},
  "word_of_day": {{
    "word": "Simple Year 1/2 vocabulary word",
    "meaning": "Short kid-friendly definition",
    "example": "One short sentence using the word (can mention Miraan)"
  }},
  "flag_of_day": {{
    "country": "Country name",
    "code": "2-letter lowercase ISO country code (e.g. gb, in, jp, fr, au)",
    "capital": "Capital city name",
    "fact": "One short, fun fact for a 6-year-old"
  }},
  "joke": {{
    "q": "Clean, silly kid-friendly joke setup?",
    "a": "Funny punchline!"
  }},
  "riddle": {{
    "q": "Short, clever, kid-friendly riddle for a 6-year-old?",
    "a": "Simple, fun answer!"
  }},
  "story": {{
    "title": "Short playful title featuring Miraan",
    "visual": "4 emojis separated by arrows showing the story plot",
    "text": "A warm, imaginative 3-4 sentence story starring Miraan.",
    "moral": "One simple, positive life lesson."
  }},
  "english": {{
    "1": [ {{ "q": "...", "opts": ["a","b","c","d"], "a": "..." }} ],
    "2": [ {{ "q": "...", "opts": ["a","b","c","d"], "a": "..." }} ]
  }},
  "science": {{
    "1": [ {{ "q": "...", "opts": ["a","b","c","d"], "a": "..." }} ],
    "2": [ {{ "q": "...", "opts": ["a","b","c","d"], "a": "..." }} ]
  }},
  "geography": {{
    "1": [ {{ "q": "...", "visual": "<span class='text-7xl'>🇬🇧</span>", "opts": ["a","b","c","d"], "a": "..." }} ],
    "2": [ {{ "q": "...", "visual": "<span class='text-7xl'>🇯🇵</span>", "opts": ["a","b","c","d"], "a": "..." }} ]
  }},
  "art": {{
    "1": [ {{ "q": "...", "visual": "<span class='text-5xl'>🎨</span>", "opts": ["a","b","c","d"], "a": "..." }} ],
    "2": [ {{ "q": "...", "visual": "<span class='text-5xl'>🖌️</span>", "opts": ["a","b","c","d"], "a": "..." }} ]
  }},
  "history": {{
    "1": [ {{ "q": "...", "visual": "<span class='text-5xl'>🏰</span>", "opts": ["a","b","c","d"], "a": "..." }} ],
    "2": [ {{ "q": "...", "visual": "<span class='text-5xl'>📜</span>", "opts": ["a","b","c","d"], "a": "..." }} ]
  }}
}}

Rules:
- Include 4 unique questions per array for english, science, geography, art, and history (both year 1 and year 2).
- Every answer "a" must exactly match one string inside "opts".
- Use British English spelling (colour, metre, autumn).
- For flag_of_day.code, use a valid 2-letter lowercase ISO country code so FlagCDN images load properly.
"""

payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"responseMimeType": "application/json"},
}

result = None
for model in MODELS_TO_TRY:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={API_KEY}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    for attempt in range(2):
        try:
            print(f"Trying {model} (attempt {attempt + 1})...")
            with urllib.request.urlopen(req, timeout=120) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8")
            print(f"{model} returned HTTP {e.code}: {body}")
            if e.code in (429, 500, 503) and attempt == 0:
                time.sleep(5)
                continue
            break
        except (TimeoutError, urllib.error.URLError) as e:
            print(f"{model} timed out or had a network error: {e}")
            if attempt == 0:
                time.sleep(5)
                continue
            break
    if result is not None:
        break

if result is None:
    raise RuntimeError("All Gemini models were temporarily unavailable. Please re-run shortly.")

raw_text = result["candidates"][0]["content"]["parts"][0]["text"]
data = json.loads(raw_text)
data["date"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")

# Shuffle answer options for every quiz question so the correct answer isn't always first
for subject in ("english", "science", "geography", "art", "history"):
    if subject in data:
        for year in ("1", "2"):
            for q in data[subject].get(year, []):
                if "opts" in q and isinstance(q["opts"], list):
                    random.shuffle(q["opts"])

with open("daily_questions.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("Successfully updated daily_questions.json for", data["date"])
