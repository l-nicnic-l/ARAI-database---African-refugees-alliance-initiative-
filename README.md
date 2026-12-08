# ARAI Management Dashboard

A local Streamlit app for managing active students, student stories, and waitlisted students. Data is stored in `ARAI.db` next to `app.py`.

## Requirements

- Python 3.10 or newer

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

On startup, the app adds any missing student columns to the existing `students` table without deleting existing records. Back up `ARAI.db` before making changes to important data.

In **Active Students** or **Waitlist Students**, open the **Edit Record** tab, select a record by ID and name, update its fields, and choose **Save Record Changes**. The existing add-record tabs remain available.

## Import current students from Word

The enrollment importer accepts a document path, so the file can stay in Downloads. From the project folder, run:

```bash
python import_from_word.py --current "/Users/nicholas/Downloads/OFFICIAL SCHOOL ENROLLMENT_061851.docx"
```

It imports names, normalized sex values, and numeric ages from each matching table into `students`. Missing or non-numeric ages are left blank; observations are not imported. The importer adds rows without replacing existing students.

## Import waitlist students from Word

Install dependencies as above, then run the importer with a `.docx` roster:

```bash
python -m pip install -r requirements.txt
python import_from_word.py "ARAI WAITLIST_040435.docx"
```

The importer adds numbered student rows to `waitlist_students`, skips blank rows and exact matches already in the table, and uses each repeated village heading for `village_settlement`. It maps name, sex, birth year, class, nationality, and status. The source roster does not include school admission numbers, so those remain blank.

To intentionally clear the existing waitlist and replace it with this roster, run `python import_from_word.py --replace "ARAI WAITLIST_040435.docx"` and type `REPLACE` when prompted. Back up `ARAI.db` first; deleting waitlist students also deletes any linked waitlist stories or needs.

The sidebar contains only **Active Students**, **Student Stories**, and **Waitlist Students**. This changes which workflows are available in the app; it does not delete database tables or records.
