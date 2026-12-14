# brewing.affairs

A personalized daily newspaper. Each reader sets up a profile once, and the app collects
the day's news, has Claude write it at the length they like, and lays it out as a
broadsheet PDF. The long-term goal is a printed paper delivered to the reader.

## How it works

1. **Portal** (HTML and JavaScript): the reader picks countries, topics, people to follow,
   reading style, section order and puzzles.
2. **API** (FastAPI): saves the profile and adds a print job to a queue.
3. **Worker**: runs the two main scripts.
   - `tools/fetch_news.py` collects news and market data, and Claude writes the stories.
   - `tools/generate_pdf.py` lays out the pages.

## Run it locally

You need Python 3 and API keys from [Anthropic](https://console.anthropic.com) and
[NewsAPI](https://newsapi.org).

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r brewing-affairs/requirements.txt
cp .env.example .env        # then add your two API keys
cd brewing-affairs
python3 app.py
```

Open http://localhost:3000. Generating a full paper takes 8 to 9 minutes and uses paid
Anthropic credits.

## Status

This is a working prototype that runs locally. It is not hosted yet, and email delivery and
Google sign-in need their own account keys.

Known limits, and the next things to work on:

- Stories are written from short feed summaries, and sometimes from a headline alone. Nothing
  yet checks the finished text against its source.
- Section titles can promise more personalization than the story selection delivers.
- Of the "Keep It Out" choices, only violence is filtered, and for every reader.

## More detail

- `brewing-affairs/README.md`: the app in more depth
- `DEPLOYMENT.md`: steps for hosting it

Early scaffolding was adapted from the open-source GPT-Newspaper project. See
`brewing-affairs/LICENSE-gpt-newspaper`.
