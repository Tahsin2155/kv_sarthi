# KV Sarthi

AI-based school chatbot for PM SHRI KV Dalgaon (Class XII AI 843 capstone, Group C).
Built with help from AI tools (Claude) by the team; see the project file.

Code map: `app.py` (Streamlit UI), `kvsarthi/bot.py` (online/offline switch), `gemini_client.py` (Interactions API), `classifier.py` (intents), `retriever.py` (TF-IDF fact search), `templates.py` (offline answers), `knowledge.py` + `data/` (facts and training questions), `evaluate.py` + `tests/`.

## How it works
1. Every question goes to **Gemini** (`gemini-3.5-flash-lite`, via the Interactions API with `store=False` so chats are not kept by Google) together with the *whole* school knowledge file and the recent chat.
2. If Gemini is unavailable (no key, no internet, timeout), the offline path runs: a **local intent classifier** handles greetings/contact/off-topic, and a **TF-IDF retrieval** step (word + character n-grams, cosine similarity) finds the matching school facts, which a **template** formats. Broad questions ("exams") get a topic menu, compound questions ("start and end") are split and answered in parts.
3. A small chat state (last topic, class, subject, exam) is updated in both modes, so offline follow-ups like "and closing?" still work.

## Run
```
pip install -r requirements.txt
cp .env.example .env     # add GEMINI_API_KEY
streamlit run app.py
```
Sidebar: "Force offline mode" to demo the fallback.

## Fill in school facts
Edit `data/knowledge.json` (school facts + aliases). Anything still `TODO` is treated as unknown; the bot will say it doesn't know and point to the school office. Some facts (sports, ICT, NCC, principal, school codes) come from the school website, https://210cobracrpf.kvs.ac.in/ ; several of those pages were last updated in 2024-25, so re-check them before the final demo.

## Test and evaluate
```
python -m pytest -q
python evaluate.py        # classifier metrics -> results/eval_classifier.md, retrieval vs keyword baseline -> results/eval_retrieval.md
```
