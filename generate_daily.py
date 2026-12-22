from datetime import datetime
import json
import os
import urllib.request
import urllib.error

API_KEY = os.environ["GEMINI_API_KEY"]
URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={API_KEY}"

focus = {
    "year1_focus": "General UK Year 1 curriculum",
    "year2_focus": "General UK Year 2 curriculum",
    "geography_focus": "World flags and capital cities",
}
if os.path.exists("weekly_focus.json"):
  with open("weekly_focus.json", "r", encoding="utf-8") as f:
    focus.update(json.load(f))

prompt = f"""
You are a friendly UK Primary School teacher for Year 1 and Year 2 (Key Stage 1).
Generate fresh, accurate, kid-friendly daily content aligned with the UK National Curriculum for a curious 6-year-old boy named Miraan.

THIS WEEK'S PRIORITY TOPICS:
- Year 1 focus: {focus['year1_focus']}
- Year 2 focus: {focus['year2_focus']}
- Geography (Flags & Capitals) focus: {focus['geography_focus']}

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

req = urllib.request.Request(
    URL,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read().decode("utf-8"))
except urllib.error.HTTPError as e:
    print("API Error Body:", e.read().decode("utf-8"))
    raise
  result = json.loads(resp.read().decode("utf-8"))

data = json.loads(result["candidates"][0]["content"]["parts"][0]["text"])
data["date"] = datetime.utcnow().strftime("%Y-%m-%d")

with open("daily_questions.json", "w", encoding="utf-8") as f:
  json.dump(data, f, indent=2, ensure_ascii=False)

print("Successfully updated daily_questions.json for", data["date"])
