# Screenshot Guide

The current README previously displayed older Swagger/API response captures. Those were not screenshots of the current web interface, so they were removed from the primary product walkthrough.

Capture fresh screenshots from the current deployed web application before adding images to the repository.

## Recommended screenshots

1. **Main interface:** show the left navigation, status indicator, summary cards, chat panel, and sample schedule.
2. **Date-based retrieval:** show a natural-language question such as “What do I have scheduled tomorrow?” and the assistant's answer.
3. **Semantic retrieval:** show “When is my next workshop?” and the result.
4. **Successful event mutation:** show the assistant confirming an added event and the event visible in the schedule list.
5. **Conflict handling:** show a deliberately overlapping add request being rejected.
6. **API health:** capture the /health JSON response showing PostgreSQL storage. Use this as a technical proof point, not as the primary demo screenshot.

## Capture guidance

- Use a desktop viewport around 1440 × 900 or 1366 × 768.
- Keep browser zoom at 100%.
- Use the same browser session for the retrieval and mutation captures.
- Do not include database URLs, API keys, cookies, or other secrets in screenshots.
- Avoid showing personal calendar data; use only the generated sample events.
- Save the files under a screenshots/ directory and replace this checklist in the README with actual screenshots and descriptive alt text after capturing them.
