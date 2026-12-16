# Security and privacy

## Reporting a vulnerability

Use **Security → Report a vulnerability** on GitHub if available. Otherwise,
ask the maintainer for a private channel in a new issue titled “Private
security contact requested”. Keep all details out of that issue. Include the
affected commit, system version, impact and synthetic reproduction steps in
the private report. Never send real notebooks, cache databases or credentials.

The current development branch receives fixes during beta. There are no
maintained older release branches.

## Local data

- The CLI sends page images or recognized text to Ollama on 127.0.0.1:11434.
  Use a trusted local server and local models. Model installation requires
  network access. The optional editor runs a local executable with figure crops.
- Only use trusted YAML and setup paths. The editor setting selects an
  executable that runs with your account's permissions.
- On macOS, `~/Library/Application Support/ink2md/` can contain folder and
  model settings in `locations.json`, the Vision helper, and `ink2md.sqlite3`.
  The database includes paths, transcriptions and edited figures, including
  preview data. Treat it and any SQLite sidecar files as sensitive. Removing
  a note does not clear the cache. Removing the database loses scan history
  and can cause repeat imports.
- Notes include source filenames and page numbers. Synced folders, backup
  software and vault plugins may share these files independently. Review
  generated Markdown and figures before sharing. Logs can include filenames
  and paths. Redact them before reporting issues.
