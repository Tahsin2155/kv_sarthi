# KV Sarthi

AI-based school chatbot for PM SHRI KV Dalgaon (Class XII AI 843 capstone, Group C).
Built with help from AI tools (Claude) by the team; see the project file.

Code map: `app.py` (Streamlit UI), `kvsarthi/bot.py` (online/offline switch), `gemini_client.py` (Interactions API), `classifier.py` (intents), `retriever.py` (TF-IDF fact search), `templates.py` (offline answers), `knowledge.py` + `data/` (facts and training questions), `evaluate.py` + `tests/`.

## How it works
1. Every question goes to **Gemini** (`gemini-3.1-flash-lite`, via the Interactions API with `store=False` so chats are not kept by Google) together with the *whole* school knowledge file and the recent chat.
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

## Known limits
- Some facts are still `TODO` in `data/knowledge.json` (unit tests, half-yearly exam, practicals/project marks, results and PTM, subject/stream change, canteen, auditorium, and the rules for uniform, attendance, phones, leave, ID card/gate pass, discipline). The bot says it does not know these and points to the school office.
- Dates in the knowledge file (for example the pre-board exams) are fixed text: update them when the school changes them.
- Online (Gemini) answers were tested by hand and are not scored with metrics; all numbers in `results/` are for the offline mode.
- Gemini gets 2 tries per question (config `GEMINI_ATTEMPTS`) and an 8 second timeout; after that the offline mode answers.
- The bot reads one message at a time and has no login or memory between chats; students should not type personal information.

## Test and evaluate
```
python -m pytest -q
python evaluate.py        # -> results/eval_classifier.md, eval_retrieval.md, eval_crossval.md
python tools/prepare_team_questions.py   # rebuilds data/team_questions.json from the teammates' questions
```

## About the data and evaluation
- `data/intents.json`: starter training questions, written by the AI assistant (Claude).
- `data/synthetic_train.json`: extra AI-written paraphrases for the small categories (hi, bye, thanks, what can you do). **Synthetic. Training only, never used for testing.**
- `tests/team_questions_all.json`: about 230 questions the teammates wrote for 18 topics (`tests/team_topics.json` lists each topic's intent and the facts a good answer must contain). `python tools/prepare_team_questions.py` turns them into the training file `data/team_questions.json` used by the final bot.
- Evaluation is **6-fold cross-validation** on the teammates' questions (`kvsarthi/crossval.py`): each question is tested exactly once; each round trains on about 67%, tunes two settings on 17% (validation) and scores the remaining 17% (test). Results: `results/eval_crossval.md`.
- Honest limit: the knowledge-base aliases were improved after looking at some of these questions, so the "answer correct" figure is a little optimistic.
- `tests/test_questions.json` and `tests/test_retrieval.json` are the assistant's own development checks.
- `tests/test_data_integrity.py` fails if a test question is ever found in the training data.
