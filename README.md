# 🤖 Agentic RAG Schedule Assistant

> An intelligent 30-day schedule management assistant powered by **Google Gemini, LangGraph, ChromaDB, LangChain, and FastAPI**.

The **Agentic RAG Schedule Assistant** is an AI-powered scheduling system that understands natural-language requests, retrieves relevant schedule information using **Retrieval-Augmented Generation (RAG)**, and dynamically decides when to use tools to retrieve or modify schedule data.

The system supports **adding, updating, deleting, and retrieving schedule events** such as meetings, workshops, tasks, appointments, classes, deadlines, and project activities.

The application is deployed on Render as an interactive **web demo** backed by a **FastAPI REST API** and an interactive **Swagger/OpenAPI interface**.

---

## 🌐 Live Demo

### 🚀 Interactive Web Application

https://agentic-rag-schedule-assistant-r2cm.onrender.com

### 📖 Interactive API Documentation

https://agentic-rag-schedule-assistant-r2cm.onrender.com/docs

### 🩺 API Health Check

https://agentic-rag-schedule-assistant-r2cm.onrender.com/health

The web application is the visitor-facing demo. Swagger is available separately for API exploration. Each browser session has an isolated schedule.

---

## ✨ Key Features

- 🧠 **Agentic AI workflow** using LangGraph
- 🔎 **Retrieval-Augmented Generation (RAG)** using ChromaDB
- 🤖 **Google Gemini** for natural-language understanding and reasoning
- 🛠️ Two agent tools:
  - `get_schedule`
  - `update_schedule`
- 📅 Starts each browser with its own **30-day sample schedule**
- 🔐 Isolates schedules using an opaque, HTTP-only browser-session cookie
- 💾 Persists schedule changes in SQLite locally or PostgreSQL when `DATABASE_URL` is configured
- ➕ Add new schedule events
- ✏️ Update existing events
- 🗑️ Delete schedule events
- 🔍 Retrieve events using date, time, or natural-language queries
- 🕐 Understands relative queries such as `"tomorrow"` and `"Friday afternoon"`
- ⚠️ Detects scheduling conflicts when adding events
- 🔄 Synchronizes schedule updates with the vector store
- 🚀 REST API built with FastAPI
- 📖 Automatic Swagger/OpenAPI documentation
- ☁️ Deployed on Render
- 🔐 API credentials managed using environment variables

---

# 🎯 Problem Statement

Traditional scheduling applications often require users to interact with structured forms, calendars, filters, or predefined commands.

This project explores a more natural approach:

> **What if users could simply describe what they want to know or change about their schedule using natural language?**

For example:

```text
"What do I have scheduled tomorrow?"

"Am I free Friday afternoon?"

"Add a meeting tomorrow at 3 PM."

"Move my Project Team Meeting to 5 PM."

"Remove my workshop tomorrow."
````

The assistant interprets the request, determines whether schedule information needs to be retrieved or modified, selects the appropriate tool, performs the operation, and returns a natural-language response.

---

# 🧠 Why Agentic RAG?

This project combines **Retrieval-Augmented Generation** with **agentic tool use**.

### 🔎 Retrieval-Augmented Generation

Schedule information is stored in **ChromaDB**, a vector database that enables semantic retrieval of relevant schedule entries.

Instead of relying only on the language model, the system retrieves information from the schedule before generating a response.

### 🤖 Agentic Tool Use

The Gemini-powered agent can determine whether it needs to:

```text
Retrieve information
        ↓
get_schedule
```

or:

```text
Modify schedule
        ↓
update_schedule
```

This makes the application more than a simple RAG chatbot.

The LLM acts as the reasoning layer that determines **what action is required** based on the user's request.

---

# 🏗️ System Architecture

```text
                         ┌─────────────────────┐
                         │        User         │
                         └──────────┬──────────┘
                                    │
                                    │ Natural Language
                                    ▼
                         ┌─────────────────────┐
                         │      FastAPI        │
                         │      /chat          │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │   LangGraph Agent   │
                         │                     │
                         │     Gemini LLM      │
                         └──────────┬──────────┘
                                    │
                         Agent decides action
                                    │
                  ┌─────────────────┴─────────────────┐
                  │                                   │
                  ▼                                   ▼
        ┌───────────────────┐              ┌────────────────────┐
        │   get_schedule    │              │  update_schedule   │
        └─────────┬─────────┘              └──────────┬─────────┘
                  │                                   │
                  ▼                                   ▼
        ┌───────────────────┐              ┌────────────────────┐
        │     ChromaDB      │              │  Schedule Data     │
        │   Vector Store    │◄────────────►│   CRUD Operations  │
        └─────────┬─────────┘              └────────────────────┘
                  │
                  ▼
        Relevant Schedule Context
                  │
                  ▼
        ┌─────────────────────┐
        │     Gemini LLM      │
        │  Response Generation│
        └──────────┬──────────┘
                   │
                   ▼
             Final Response
```

---

# 🔄 Agentic Workflow

The system follows an agent-driven workflow:

```text
                         User Query
                              │
                              ▼
                       Gemini Agent
                              │
                ┌─────────────┴─────────────┐
                │                           │
                ▼                           ▼
       Need schedule data?          Need modification?
                │                           │
                ▼                           ▼
        get_schedule                update_schedule
                │                           │
                └─────────────┬─────────────┘
                              │
                              ▼
                       Tool Result
                              │
                              ▼
                       Gemini Agent
                              │
                              ▼
                       Final Response
```

For example:

### Retrieval Query

```text
"What meetings do I have tomorrow?"
```

The agent determines that schedule information is required and invokes:

```text
get_schedule
```

### Modification Query

```text
"Move my Project Team Meeting to 5 PM."
```

The agent determines that the schedule needs to be modified and invokes:

```text
update_schedule
```

---

# 🛠️ Agent Tools

## 1. `get_schedule`

Retrieves relevant schedule information.

### Supports

* Date-based queries
* Time-based queries
* Morning / afternoon / evening queries
* Availability queries
* Natural-language semantic retrieval
* Schedule lookups based on user intent

### Examples

```text
"What do I have scheduled tomorrow?"

"Am I free Friday afternoon?"

"What meetings do I have this week?"

"When is my next workshop?"
```

The tool combines schedule filtering and vector-based retrieval to provide relevant schedule information to the agent.

---

## 2. `update_schedule`

Handles schedule modifications.

### Supported Operations

```text
ADD
UPDATE
DELETE
```

### ➕ ADD

Example:

```text
"Add a meeting tomorrow at 3 PM."
```

### ✏️ UPDATE

Example:

```text
"Move my Project Team Meeting to 5 PM."
```

### 🗑️ DELETE

Example:

```text
"Remove my workshop tomorrow."
```

The tool updates the underlying schedule and keeps the vector-store representation synchronized.

---

# 📅 Schedule Data

The application works with a **30-day sample schedule** containing different types of events:

* Meetings
* Workshops
* Tasks
* Appointments
* Classes
* Seminars
* Project activities
* Deadlines

Each event contains information such as:

```text
Event ID
Title
Description
Event Type
Date
Start Time
End Time
Location
Status
```

### Example Event

```json
{
  "id": "event_001",
  "title": "Project Team Meeting",
  "event_type": "meeting",
  "date": "YYYY-MM-DD",
  "start_time": "14:00",
  "end_time": "15:00",
  "location": "Online",
  "status": "scheduled"
}
```

---

# 🔎 RAG Pipeline

The Retrieval-Augmented Generation pipeline works as follows:

```text
Schedule Events
      │
      ▼
Convert Events into Text Documents
      │
      ▼
Generate Embeddings
      │
      ▼
Store Embeddings in ChromaDB
      │
      ▼
User Query
      │
      ▼
Generate Query Embedding
      │
      ▼
Similarity Search
      │
      ▼
Relevant Schedule Documents
      │
      ▼
Gemini Agent
      │
      ▼
Context-Aware Final Answer
```

For example:

```text
User:
"What meetings do I have this week?"

        ↓

Query processing

        ↓

ChromaDB similarity search

        ↓

Relevant schedule entries

        ↓

Gemini Agent

        ↓

Natural-language response
```

---

# ⚠️ Schedule Conflict Detection

The system checks for overlapping events when adding new schedule entries.

For example, if an existing event occupies:

```text
14:00 → 15:00
```

and the user requests:

```text
14:30 → 15:30
```

the system identifies the overlap instead of blindly creating the new event.

This helps prevent conflicting schedule entries.

---

# 🌐 REST API

The application is exposed through **FastAPI**.

| Endpoint    | Method | Description                            |
| ----------- | ------ | -------------------------------------- |
| `/`         | GET    | Interactive web application            |
| `/health`   | GET    | API health check                       |
| `/schedule` | GET    | Retrieve the complete schedule         |
| `/chat`     | POST   | Send natural-language schedule queries |
| `/docs`     | GET    | Interactive Swagger documentation      |

---

# 💬 Example API Request

### `POST /chat`

Request:

```json
{
  "message": "What do I have scheduled tomorrow?"
}
```

Response:

```json
{
  "response": "You have..."
}
```

The `/chat` endpoint acts as the main interface between the user and the agentic workflow.

---

# 🧪 Example Queries

The assistant can understand natural-language queries such as:

```text
What do I have scheduled tomorrow?

Am I free Friday afternoon?

What meetings do I have this week?

When is my next workshop?

Add a meeting tomorrow at 3 PM.

Move my Project Team Meeting to 5 PM.

Remove my workshop tomorrow.
```

The goal is to allow users to manage their schedule using **natural language instead of rigid commands**.

---

# 📸 Screenshots

## Swagger API

The deployed FastAPI application provides an interactive Swagger interface for testing the API.

<img width="1330" height="504" alt="home" src="https://github.com/user-attachments/assets/0761c818-17e8-4373-b61a-1ad4723fd114" />

---

## Schedule Retrieval

The `/schedule` endpoint successfully returns the 30-day schedule.

<img width="1281" height="647" alt="schedule" src="https://github.com/user-attachments/assets/163517a1-3930-41cb-bcea-d9ea5c420857" />


---

## Agentic Chat

The `/chat` endpoint allows users to interact with the schedule assistant using natural language.

<img width="1310" height="626" alt="post" src="https://github.com/user-attachments/assets/bec435ec-dc29-43dc-b9c7-f4a0c3cf02b3" />
<img width="1295" height="642" alt="post-reply" src="https://github.com/user-attachments/assets/10cd3416-e7ba-4803-8c50-772da7470500" />



---

# 🧰 Tech Stack

| Technology        | Purpose                                            |
| ----------------- | -------------------------------------------------- |
| **Python**        | Core programming language                          |
| **Google Gemini** | LLM, reasoning, and natural-language understanding |
| **LangChain**     | LLM and tool integration                           |
| **LangGraph**     | Agentic workflow orchestration                     |
| **ChromaDB**      | Vector database for semantic retrieval             |
| **RAG**           | Retrieval of relevant schedule context             |
| **FastAPI**       | REST API framework                                 |
| **Pydantic**      | Request and response validation                    |
| **Uvicorn**       | ASGI server                                        |
| **Render**        | Cloud deployment                                   |
| **GitHub**        | Version control and source management              |

---

# 📁 Project Structure

```text
agentic-rag-schedule-assistant/
│
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js
│
├── screenshots/
│   ├── swagger.png
│   ├── schedule.png
│   └── chat.png
│
├── .env.example
├── .gitignore
├── README.md
│
├── agent.py
│   └── LangGraph agent and Gemini integration
│
├── app.py
│   └── FastAPI application and API endpoints
│
├── rag.py
│   └── Gemini embeddings and ChromaDB operations
│
├── tools.py
│   └── get_schedule and update_schedule tools
│
├── schedule_data.py
│   └── 30-day sample schedule generation
│
├── schedule.json
│   └── Sample schedule data
│
└── requirements.txt
    └── Python dependencies
```

---

# 🚀 Running Locally

## Demo Data Notice

Each browser receives a separate sample schedule, identified by an opaque HTTP-only cookie. Schedule changes are stored under that browser-session key. This is session isolation, **not account authentication**: there is no sign-in, no cross-device schedule sync, and clearing the cookie starts a new sample schedule. Do not enter personal or sensitive information.

## 1. Clone the Repository

```bash
git clone https://github.com/mahika74/agentic-rag-schedule-assistant.git

cd agentic-rag-schedule-assistant
```

## 2. Install Dependencies

```bash
pip install -r requirements.txt
```

## 3. Configure the Gemini API Key

Create a `.env` file using the example values:

```text
GOOGLE_API_KEY=your_gemini_api_key
DATABASE_URL=sqlite:///./data/schedules.db
```

The local SQLite database is created automatically. In a cloud deployment with an ephemeral filesystem, configure `DATABASE_URL` to point to a persistent PostgreSQL database.

> ⚠️ Never commit your actual API key to GitHub.

## 4. Start the FastAPI Server

```bash
uvicorn app:app --host 0.0.0.0 --port 8000
```

## 5. Open the Web Demo

Open `http://localhost:8000` to use the schedule assistant interface.

## 6. Open Swagger API Documentation

Open `http://localhost:8000/docs` to inspect and test the REST API.

---

# ☁️ Deployment

The application is deployed as a **Python Web Service on Render**. The root URL serves the interactive web interface, while `/docs` exposes the API documentation and `/health` exposes the health check.

**Persistence requirement:** Render services have an ephemeral filesystem by default. Set the Render environment variable `DATABASE_URL` to a managed PostgreSQL connection string to preserve visitor schedules across restarts and deploys. The SQLite fallback is intended for local development; it is not durable on a Render Free web service. Render's free Postgres databases expire after 30 days, so use a database plan/provider with a retention period that matches your needs.

### Deployment Flow

```text
GitHub Repository
       │
       ▼
     Render
       │
       ▼
Install Dependencies
       │
       ▼
Start FastAPI with Uvicorn
       │
       ▼
Public REST API
```

### Production Start Command

```bash
uvicorn app:app --host 0.0.0.0 --port $PORT
```

### Required Environment Variable

```text
GOOGLE_API_KEY
```

The Gemini API key is stored securely as a Render environment variable and is **not included in the repository**.

---

# ✅ Quality Checks

GitHub Actions runs Python syntax checks, the deterministic offline schedule-tool evaluation, web-demo route and asset checks, and a JavaScript syntax check. The offline evaluation does not call Gemini or measure live Chroma retrieval quality; those limitations are recorded in the evaluation report.

---

# 🔐 Security

The project follows basic credential-management practices:

* API keys are not hard-coded in application source files.
* `.env` is excluded using `.gitignore`.
* `.env.example` contains only a placeholder.
* Production credentials are configured through Render environment variables.
* Sensitive credentials are not committed to GitHub.

---

# 📌 Design Decisions

## Why ChromaDB?

ChromaDB provides a lightweight vector database that integrates naturally with LangChain and is well suited for semantic retrieval of schedule information.

## Why LangGraph?

LangGraph allows the application to model the assistant as an agentic workflow where the LLM can reason about the user's request and decide whether a tool should be invoked.

## Why Gemini?

Google Gemini provides the natural-language understanding and reasoning capabilities required to interpret scheduling requests and select appropriate tools.

## Why FastAPI?

FastAPI provides a lightweight and production-friendly REST API with automatic OpenAPI schema generation and interactive Swagger documentation.

---

# 🎓 Project Objective

This project demonstrates the practical integration of:

```text
LLMs
  +
RAG
  +
Vector Databases
  +
Tool Calling
  +
Agentic Workflows
  +
REST APIs
  +
Cloud Deployment
```

Rather than building a simple question-answering chatbot, the system demonstrates how an LLM can interact with **external data, vector retrieval, and executable tools** to perform meaningful schedule operations.

---

# 🔮 Future Improvements

Potential extensions include:

* 🔐 User authentication and personalized schedules
* 📆 Google Calendar integration
* 🔔 Automated reminders and notifications
* 👥 Multi-user schedule management
* 🧠 Long-term agent memory
* 🔄 Recurring events
* 🌍 Time-zone aware scheduling
* 📊 Schedule analytics and productivity insights
* 🗣️ Voice-based schedule interaction

---

# 👩‍💻 Author

## Mahika Bommana

**B.Tech Computer Science Student | AI/ML**

Interested in:

* Artificial Intelligence
* Machine Learning
* Agentic AI
* RAG Systems
* Software Development
* Emerging Technologies

---

## ⭐ Project Highlights

```text
✓ Agentic AI
✓ Retrieval-Augmented Generation
✓ ChromaDB
✓ Google Gemini
✓ LangGraph
✓ LangChain
✓ Tool Calling
✓ Schedule CRUD Operations
✓ Conflict Detection
✓ FastAPI
✓ Swagger / OpenAPI
✓ Cloud Deployment
✓ Render
```

---

> Built as a practical implementation of **Agentic AI + RAG + Tool Calling + Vector Databases + Cloud Deployment**.

```

