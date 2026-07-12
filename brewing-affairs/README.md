# brewing.affairs

brewing.affairs is a multi-agent pipeline that generates a personalized daily publication tailored to your topics and interests. Each issue is curated, written, critiqued, designed, and published entirely by AI — with your chosen layout and color theme.

## Agent Pipeline

Seven specialized agents run in sequence via LangGraph:

1. **Search Agent** — Finds the latest and most relevant news via Tavily
2. **Curator Agent** — Filters and selects the 5 most relevant sources per topic
3. **Writer Agent** — Drafts a full article from the curated sources
4. **Critique Agent** — Reviews the article and sends it back for revision if needed
5. **Designer Agent** — Renders each article into an HTML page
6. **Editor Agent** — Assembles all articles into the selected layout with color theme
7. **Publisher Agent** — Saves the final issue as `journal.html`

## Getting Started

### Prerequisites

- Tavily API Key — [Sign Up](https://tavily.com/)
- Anthropic API Key — [Sign Up](https://console.anthropic.com/)

### Installation

1. Install requirements
   ```sh
   pip install -r requirements.txt
   ```
2. Set your API keys in `.env`
   ```
   TAVILY_API_KEY=your_key
   ANTHROPIC_API_KEY=your_key
   ```
3. Run the app
   ```sh
   python app.py
   ```
4. Open in browser: `http://localhost:3000/`

## Themes

Three color themes available at issue generation:
- **B&W** — WSJ / Washington Post style
- **Blue** — Toronto Star style
- **Red** — Times of India style

## Notes

- Frontend runs on port 3000, backend on port 8000
- Claude (claude-sonnet-4-6) powers the curator, writer, and critique agents
- Original pipeline architecture adapted from the open-source GPT-Newspaper project
