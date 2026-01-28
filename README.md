# Book Cover Lab

Local-first Streamlit app for generating book cover concepts and AI-assisted cover images using the OpenAI API.

## Features
- Generate 10 cover concepts from your metadata.
- Generate cover images from selected concepts (4/8/12 at a time).
- Refine a cover with additional instructions.
- Optional typography overlay (title + author) using PIL.
- Export selected covers with metadata JSON.
- All outputs saved locally under `outputs/<book_slug>/<timestamp>/` with session history.

## Setup

### 1) Install dependencies
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2) Configure environment
Copy `.env.example` to `.env` and set your API key:
```bash
cp .env.example .env
```

Then set:
```
OPENAI_API_KEY=your_key_here
```

### 3) Run the app
```bash
streamlit run app.py
```

## Outputs
- Generated assets are stored in `outputs/<book_slug>/<timestamp>/`.
- `session_history.jsonl` logs each generation/export event.

## Reference Images Disclaimer
Reference images are used only to guide mood, lighting, and texture. Do **not** upload copyrighted covers you want to imitate. The app does not scrape external sites.

## Notes
- Customize models in the sidebar if you want to try a different OpenAI text or image model.
- The app is genre-agnostic and supports both fiction and nonfiction.
