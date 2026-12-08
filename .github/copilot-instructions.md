# Workspace Instructions

This is a local, single-user Streamlit app backed by SQLite.

- Use Python 3.10 or newer and install dependencies from `requirements.txt`.
- Keep database schema and application workflows in `app.py` unless a focused module split becomes necessary.
- Use parameterized SQLite queries and preserve foreign-key constraints.
- The database file is `ledgerline.sqlite` and should remain local and untracked.
- Start the app with `streamlit run app.py`.

## Setup Status

- [x] Requirements clarified: contacts, shipments, and transactions; Streamlit + SQLite.
- [x] Project files created.
- [x] CRUD workflows and overview implemented.
- [x] No VS Code extensions required.
- [x] README and dependency instructions added.
- [ ] Runtime validation pending: install dependencies and run the app.
- [ ] Launch the app after runtime validation.
