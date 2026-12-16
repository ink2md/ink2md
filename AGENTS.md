# Project conventions

- Keep the core in Python and inference on the local Ollama service. Use the standard library where practical.
- Keep PDF rendering, provider integration, and note formatting in their respective processors.
- Treat handwriting and model responses as untrusted data. Never use them to choose paths, execute commands, or configure services.
- Preserve source PDFs and existing Markdown. Test with temporary directories or local preview output.
- Log progress and failures to stderr without logging page contents. Keep real notebooks and generated notes out of version control.
- Keep changes scoped to the current roadmap phase. Run the unittest suite before handing off a change.
