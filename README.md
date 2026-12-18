# AI Executive Assistant (Google Calendar + Gmail)

A local-first AI Executive Assistant built with **FastAPI**, **Streamlit**, **SQLite**, and **Gemini (`gemini-3.1-flash-lite`)**. It connects directly to your Google Calendar and Gmail via OAuth 2.0 to perform CRUD operations, maintain persistent memory across conversations, and deliver an automated 9:00 AM daily brief.

## Features

* **Google Calendar CRUD:** List, create, update, and delete events using natural language.
* **Gmail CRUD:** Search, read, send, label/archive, and trash emails directly from the chat interface.
* **Automated 9:00 AM Daily Brief:** Scheduled with `APScheduler` (`Asia/Kolkata`) to summarize today's schedule, priority/unread emails, and relevant memory, and email the brief to the user. Includes a **"Run 9:00 AM Brief Now"** button in the UI for instant testing.
* **Persistent Memory (SQLite):** Automatically extracts and upserts durable context (`person`, `preference`, `project`, `action_item`, `deadline`, `context`) after every interaction and injects it into subsequent turns.
* **Interactive UI:** Streamlit chat interface with a live **Persistent Memory** sidebar.

## Architecture & Project Structure

```text
teamie-exec-assistant/
├── app/
│   ├── main.py              # FastAPI server + APScheduler (9:00 AM job)
│   ├── config.py            # Environment variable configuration
│   ├── google_auth.py       # OAuth 2.0 flow (credentials.json -> token.json)
│   ├── calendar_tools.py    # Calendar CRUD: list, create, update, delete
│   ├── gmail_tools.py       # Gmail CRUD: search, read, send, label, trash
│   ├── memory.py            # SQLite memory, chat history, and brief storage
│   ├── agent.py             # Gemini function-calling loop + memory extraction
│   └── brief.py             # 9:00 AM daily brief generator & email sender
├── ui/
│   └── streamlit_app.py     # Chat UI + live Memory viewer + Brief trigger
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Prerequisites

* **Python 3.10+**
* A **Gemini API key** from [Google AI Studio](https://aistudio.google.com/)
* A **Google Cloud project** with the **Google Calendar API** and **Gmail API** enabled (free Standard Tier—no billing required)

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/Aparna-k246/teamie-exec-assistant.git
cd teamie-exec-assistant
```

### 2. Configure Google OAuth (`credentials.json`)

1. Open the [Google Cloud Console](https://console.cloud.google.com/) and create a project (e.g., `teamie-exec-assistant`).
2. Go to **APIs & Services → Library** and enable:
   * **Google Calendar API**
   * **Gmail API**
3. Go to **Google Auth Platform → Branding / Audience** (OAuth consent screen):
   * Select **External** and fill in the required app name and contact email.
   * Keep the publishing status in **Testing** mode.
   * Under **Test users**, add your Gmail address.
4. Go to **Clients → + Create client**:
   * Application type: **Desktop app**
   * Download the JSON file, rename it to `credentials.json`, and place it in the project root (`teamie-exec-assistant/credentials.json`).

### 3. Create Virtual Environment & Install Dependencies

```powershell
python -m venv .venv

# Windows PowerShell (if script execution is restricted)
Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

*(On macOS/Linux, activate with `source .venv/bin/activate`.)*

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```env
GEMINI_API_KEY=your_gemini_api_key_here
LLM_MODEL=gemini-3.1-flash-lite
TIMEZONE=Asia/Kolkata
USER_EMAIL=your_gmail@gmail.com
BRIEF_HOUR=9
BRIEF_MINUTE=0
BACKEND_URL=http://localhost:8000
```

## Running Locally

Start the backend and UI in **two separate terminals** inside `teamie-exec-assistant/`.

### Terminal 1 — FastAPI Backend

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

API docs will be available at `http://localhost:8000/docs`.

### Terminal 2 — Streamlit UI

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run ui/streamlit_app.py
```

The UI will open at `http://localhost:8501`.

> **Port Conflict Note:** If another service is already using port `8000`, run the backend on `8001` (`uvicorn app.main:app --reload --port 8001`) and set `$env:BACKEND_URL="http://localhost:8001"` before starting Streamlit.

### First-Time OAuth Login

On your very first Calendar or Gmail request in the chat UI:

1. A browser tab will open asking you to sign in with Google.
2. Check **Select all** permissions and click **Continue** (if prompted that the app is unverified, click **Continue** since it is in Testing mode).
3. Once completed, `token.json` is saved locally so future runs authenticate automatically.

## Example Prompts to Try

* **Calendar Read:** `"List my next 5 calendar events"`
* **Calendar Create:** `"Schedule a meeting called 'Teamie Sync' tomorrow from 10:00 AM to 10:30 AM"`
* **Gmail Read:** `"Show my latest 3 emails from inbox"`
* **Memory Update:** `"Remember that I prefer morning meetings before 11 AM"`
* **Morning Brief:** Click **"Run 9:00 AM Brief Now"** in the left sidebar to generate and email the brief immediately.

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Health check and scheduled brief time |
| `POST` | `/api/chat` | Send a chat message (runs Gemini tool loop + memory update) |
| `GET` | `/api/memories` | List stored persistent memories |
| `DELETE` | `/api/memories/{memory_id}` | Delete a specific memory entry |
| `POST` | `/api/brief/run` | Manually trigger the 9:00 AM daily brief |
| `GET` | `/api/brief/latest` | Retrieve the most recently generated brief |

## Security Note

Sensitive and local-only files are excluded via `.gitignore` and should never be committed:

* `.env`
* `credentials.json`
* `token.json`
* `*.db` (`assistant_memory.db`)
* `.venv/`