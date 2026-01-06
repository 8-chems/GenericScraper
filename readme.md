# Generic Scraper Streamlit App

This project is a powerful, highly configurable data scraping and analysis tool, built with [Streamlit](https://streamlit.io/). It enables you to:

- Scrape web pages using custom or AI-augmented schemas.
- Quickly transform scraped data into structured formats (JSON/CSV).
- Validate, format, and explore results in an intuitive UI.
- Leverage integrated RAG (Retrieval-Augmented Generation) search on extracted data.
- Export results, clear session data, and rerun jobs—all from the browser.

---

## 🚀 Quick Start

1. **Install dependencies**  
   Create a virtual environment (recommended), then:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application**  
   ```bash
   streamlit run streamlit_app.py
   ```

3. **Open in your browser** (usually at [http://localhost:8501](http://localhost:8501))

---

## 🧩 Features

- 🏗️ **Custom & AI Schema:** Build or load data extraction schemas. Let the AI help you if needed!
- 🔗 **URL Input:** Input a list of pages to scrape, with support for bulk and single links.
- 🤖 **LLM-powered Extraction:** Utilizes LLMs (like Groq) for complex data structure extraction.
- ✅ **Schema Validation:** See instantly if your extracted data matches the expected schema.
- 📊 **Result Exploration:** View extracted data in table and detail form. See errors at a glance.
- 💾 **Export:** Download results as JSON or CSV.
- ♻️ **Clear/Restart:** Instantly clear results and restart a new scrape.

---

## 🛠️ Configuration

See `config.yaml` (if present) or modify parameters within the Streamlit UI for:
- LLM provider settings
- Advanced scraping options (e.g., content processing, scraping delays)
- Storage paths

---

## 📁 Project Structure

- `streamlit_app.py` – Main UI logic & orchestration.
- `main_scraper.py` – Core scraping logic.
- `core/schema/` – Schema management and validation.
- `core/llm/` – LLM interface and caching.
- `storage/` – Persistent storage (JSON/Vector stores, embeddings).
- `ui/` – UI components, utilities, and session management.

---

## ⚡ Advanced

- Embeddings/RAG: Vectorizes extracted content for similarity-based search in the app.
- Debug Logs: Check `.cursor/debug.log` for step-by-step process logs.
- Multi-threading: Scraping jobs run in the background, UI remains responsive.

---

## 🤝 Contributing

PRs and issues are welcome! Please lint your code and follow the component structure. For major changes, open an issue to discuss first.

---

## 📣 License

MIT (see `LICENSE`)

---

*Happy scraping! 🚀*  
Contact: [your-email@example.com]

