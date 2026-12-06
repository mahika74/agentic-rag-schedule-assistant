# Offline tool evaluation

Run from the repository root:

\`\`\`bash
python evaluation/run_offline_evaluation.py
\`\`\`

The runner imports the repository's \`tools.py\`. It stubs only the LangChain
\`@tool\` decorator and the Chroma synchronization boundary so deterministic
tool logic can be exercised without LangChain, Chroma, Google credentials or
network access.

Coverage includes date/time retrieval, free-time responses, the retrieval
handoff contract, relative-date parsing, ADD validation/conflict detection,
UPDATE validation and overlap prevention, atomic updates, DELETE operations,
query-to-event resolution, and invalid-input handling.

**Interpretation:** the pass rate is for deterministic schedule-tool scenarios.
It is not Gemini tool-selection accuracy, real Chroma Recall@K, or deployed
end-to-end latency. A live evaluation of those components requires a valid
\`GOOGLE_API_KEY\`, the installed project dependencies, and a curated set of
expected tool calls and expected retrieval results.
