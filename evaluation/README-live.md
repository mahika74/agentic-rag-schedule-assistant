# Live Gemini + Chroma evaluation

This benchmark runs the repository's actual LangGraph agent, Gemini chat model,
Gemini embedding model, Chroma vector store and schedule tools.

It uses a temporary synthetic seven-event schedule and a uniquely named
temporary Chroma collection. ADD, UPDATE and DELETE cases modify only that
temporary fixture. It does not call the deployed Render app or touch deployed
schedule data.

## Requirements

- Python 3.10+
- Dependencies from the repository's \`requirements.txt\`
- A valid Gemini API key with access to \`gemini-3.5-flash-lite\` and
  \`gemini-embedding-001\`

## Run locally (Windows PowerShell)

From the repository root:

\`\`\`powershell
git checkout main
git pull origin main
python -m pip install -r requirements.txt
$env:GOOGLE_API_KEY = "YOUR_GEMINI_API_KEY"
python evaluation/run_live_gemini_chroma.py
Remove-Item Env:GOOGLE_API_KEY
\`\`\`

Alternatively, put \`GOOGLE_API_KEY=...\` in the repository-root \`.env\`
file. The script loads that file through python-dotenv. Never commit \`.env\`
or paste the API key into chat or source code.

## Metrics produced

- **Tool-selection accuracy:** expected tool and (for mutations) expected
  ADD/UPDATE/DELETE action invoked across eight scripted prompts.
- **Retrieval Hit@5:** expected event ID appeared in the actual Chroma-backed
  \`get_schedule\` tool result for five semantic retrieval prompts.
- **Mutation success:** isolated ADD, UPDATE and DELETE operations produced
  the expected state change in the temporary schedule.
- **End-to-end latency:** per-case and aggregate local Gemini + embedding +
  tool execution time.

The script writes \`evaluation/live_gemini_chroma_results.json\`.

## Interpretation

This is an eight-case integration smoke test, not a statistically conclusive
production benchmark. It does not measure deployed Render latency, production
user task success, or general-purpose RAG quality. Report the actual output
rather than assuming the results will be 100%.
