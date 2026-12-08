# Toy Gift Shop - AI Gift Finder

Chatbot that recommends toys by child's age, budget and interests.

## Files
- `bot.py` - the AI logic (model, tool, rules)
- `search.py` - product search (synonyms, plurals, relevance)
- `app.py` - web API (`/chat`, `/health`) and chat page
- `static/index.html` - the chat page
- `excel_to_catalog.py` - turns the shop's Excel sheet into `catalog.json`
- `gift_finder_multi.py` - command-line version for quick testing
- `test_search.py`, `test_api.py` - automatic tests

## Setup
1. `uv add -r requirements.txt`
2. Create `.env` (see `.env.example`) with your API key.

## Update products
1. Edit `Toy_Gift_Shop_Products.xlsx` (see its Instructions sheet).
2. `uv run excel_to_catalog.py Toy_Gift_Shop_Products.xlsx`
3. Restart the server.

## Run
- Web: `uv run uvicorn app:app --reload` then open http://127.0.0.1:8000
- Command line: `uv run gift_finder_multi.py`

## Test
- `uv run test_search.py`
- `uv run test_api.py`

## Before going live
- Set `ALLOWED_ORIGINS` to the shop's website address (default allows all).
- Replace example.com product links with real ones.
- Put API keys in the host's environment variables, never in Git.
