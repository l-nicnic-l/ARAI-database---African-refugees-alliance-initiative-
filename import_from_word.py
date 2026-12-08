import argparse
from contextlib import closing
import re
import sqlite3
from pathlib import Path

try:
    from docx import Document
except ModuleNotFoundError as error:
    if error.name != "docx":
        raise
    raise SystemExit(
        "Missing dependency 'python-docx'. Install it with "
        "'python -m pip install -r requirements.txt' using the same Python "
        "environment that runs this script."
    ) from error


DB_PATH = Path(__file__).resolve().with_name("ARAI.db")
DEFAULT_DOCX_PATH = Path(__file__).resolve().with_name(
    "ARAI WAITLIST_040435.docx"
)
REQUIRED_WAITLIST_COLUMNS = {
    "name",
    "sex",
    "birth_year",
    "class_name",
    "nationality",
    "status",
    "village_settlement",
}
HEADER_COLUMNS = {
    0: "NO",
    2: "NAME",
    3: "SEX",
    4: "BORN IN",
    5: "CLASS",
    6: "NATIONALITY",
    7: "STATUS",
}
STUDENT_NUMBER = re.compile(r"\d+\.?")
SECTION_NUMBER = re.compile(r"^[IVXLCDM]+[.)]\s+", re.IGNORECASE)
CURRENT_STUDENT_SEX = {
    "M": "Male",
    "MALE": "Male",
    "F": "Female",
    "FEMALE": "Female",
}


def import_waitlist_students_from_docx(
    file_path, database_path=DB_PATH, *, replace_existing=False
):
    """Import the village-section roster format into the waitlist table."""
    doc = Document(file_path)
    if not doc.tables:
        raise ValueError("The Word document has no tables to import.")

    imported_count = 0
    skipped_count = 0

    with closing(sqlite3.connect(database_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        existing_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(waitlist_students)")
        }
        missing_columns = REQUIRED_WAITLIST_COLUMNS - existing_columns
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise RuntimeError(
                f"The waitlist_students table is missing required columns: {missing}"
            )

        with conn:
            if replace_existing:
                conn.execute("DELETE FROM waitlist_students")
                conn.execute(
                    "DELETE FROM sqlite_sequence WHERE name = ?",
                    ("waitlist_students",),
                )

            for table_number, table in enumerate(doc.tables, start=1):
                if not table.rows:
                    continue

                header = [cell.text.strip().upper() for cell in table.rows[0].cells]
                if len(header) < 8 or any(
                    header[index] != expected
                    for index, expected in HEADER_COLUMNS.items()
                ):
                    raise ValueError(
                        f"Word table {table_number} does not have the expected "
                        "roster columns: No, Name, Sex, Born In, Class, "
                        "Nationality, Status."
                    )

                village = None
                for row_number, row in enumerate(table.rows[1:], start=2):
                    cells = [cell.text.strip() for cell in row.cells]
                    if not any(cells):
                        continue

                    if len(set(cells)) == 1:
                        village = SECTION_NUMBER.sub("", cells[0]).strip()
                        continue

                    if len(cells) < 8:
                        raise ValueError(
                            f"Word table {table_number}, row {row_number} has "
                            f"{len(cells)} columns; expected at least 8."
                        )

                    if not STUDENT_NUMBER.fullmatch(cells[0]):
                        raise ValueError(
                            f"Word table {table_number}, row {row_number} is "
                            "neither a student row nor a village heading."
                        )

                    name, sex, birth_year = cells[2], cells[3], cells[4]
                    class_name, nationality, status = cells[5], cells[6], cells[7]
                    if not name:
                        raise ValueError(
                            f"Word table {table_number}, row {row_number} "
                            "has no student name."
                        )

                    try:
                        parsed_birth_year = int(birth_year) if birth_year else None
                    except ValueError:
                        raise ValueError(
                            f"Word table {table_number}, row {row_number} has "
                            f"an invalid birth year: {birth_year!r}."
                        ) from None

                    values = (
                        name,
                        sex or None,
                        parsed_birth_year,
                        class_name or None,
                        nationality or None,
                        status or None,
                        village or None,
                    )
                    existing = conn.execute(
                        """
                        SELECT 1
                        FROM waitlist_students
                        WHERE name = ?
                          AND sex IS ?
                          AND birth_year IS ?
                          AND class_name IS ?
                          AND nationality IS ?
                          AND status IS ?
                          AND village_settlement IS ?
                        LIMIT 1
                        """,
                        values,
                    ).fetchone()
                    if existing:
                        skipped_count += 1
                        continue

                    conn.execute(
                        """
                        INSERT INTO waitlist_students (
                            name, sex, birth_year, class_name, nationality,
                            status, village_settlement
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        values,
                    )
                    imported_count += 1

    return imported_count, skipped_count


def import_current_students_from_docx(file_path, database_path=DB_PATH):
    """Import name, sex, and age from all enrollment roster tables."""
    doc = Document(file_path)
    if not doc.tables:
        raise ValueError("The Word document has no tables to import.")

    imported_count = 0
    missing_age_count = 0
    omitted_observation_count = 0

    with closing(sqlite3.connect(database_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        existing_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(students)")
        }
        missing_columns = {"name", "sex", "age"} - existing_columns
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise RuntimeError(
                f"The students table is missing required columns: {missing}"
            )

        with conn:
            for table_number, table in enumerate(doc.tables, start=1):
                if not table.rows:
                    continue

                header = [cell.text.strip().upper() for cell in table.rows[0].cells]
                if (
                    len(header) < 5
                    or header[0] != "NO"
                    or header[1] not in {"NAME", "NAMES"}
                    or header[2] not in {"SEX", "GENDER"}
                    or header[3] != "AGE"
                    or header[4] != "OBSERVATION"
                ):
                    raise ValueError(
                        f"Word table {table_number} does not have the expected "
                        "enrollment columns: No, Names, Sex/Gender, Age, "
                        "Observation."
                    )

                for row_number, row in enumerate(table.rows[1:], start=2):
                    cells = [cell.text.strip() for cell in row.cells]
                    if not any(cells):
                        continue
                    if len(cells) < 5:
                        raise ValueError(
                            f"Word table {table_number}, row {row_number} has "
                            f"{len(cells)} columns; expected at least 5."
                        )

                    name = cells[1]
                    if not name:
                        raise ValueError(
                            f"Word table {table_number}, row {row_number} "
                            "has no student name."
                        )

                    sex_text = cells[2].upper()
                    sex = CURRENT_STUDENT_SEX.get(sex_text)
                    if sex_text and sex is None:
                        raise ValueError(
                            f"Word table {table_number}, row {row_number} has "
                            f"an unsupported sex value: {cells[2]!r}."
                        )

                    age_text = cells[3]
                    if age_text.isdecimal():
                        age = int(age_text)
                    else:
                        age = None
                        missing_age_count += 1

                    if cells[4]:
                        omitted_observation_count += 1

                    conn.execute(
                        "INSERT INTO students (name, sex, age) VALUES (?, ?, ?)",
                        (name, sex, age),
                    )
                    imported_count += 1

    return imported_count, missing_age_count, omitted_observation_count


def main():
    parser = argparse.ArgumentParser(
        description="Import students from Word tables into ARAI.db."
    )
    parser.add_argument(
        "file",
        type=Path,
        nargs="?",
        default=DEFAULT_DOCX_PATH,
        help=(
            "Word roster with village heading rows and columns for No, Name, "
            "Sex, Born In, Class, Nationality, and Status "
            f"(default: {DEFAULT_DOCX_PATH.name})"
        ),
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Delete all existing waitlist students before importing this roster.",
    )
    parser.add_argument(
        "--current",
        action="store_true",
        help=(
            "Import an enrollment roster with No, Names, Sex/Gender, Age, "
            "and Observation columns into the active students table."
        ),
    )
    args = parser.parse_args()
    if not args.file.is_file():
        parser.error(f"Word document not found: {args.file}")

    if args.current and args.replace:
        parser.error("--replace applies only to waitlist imports.")

    if args.current:
        imported_count, missing_age_count, omitted_observation_count = (
            import_current_students_from_docx(args.file)
        )
        print(
            f"Successfully imported {imported_count} active student records. "
            f"{missing_age_count} missing or non-numeric age value(s) were "
            "left blank; "
            f"{omitted_observation_count} nonblank observation(s) were omitted."
        )
        return

    if args.replace and input(
        "This will delete every waitlist student before importing. "
        "Type REPLACE to continue: "
    ) != "REPLACE":
        parser.exit(1, "Cancelled; no waitlist records were changed.\n")

    imported_count, skipped_count = import_waitlist_students_from_docx(
        args.file, replace_existing=args.replace
    )
    print(
        f"Successfully imported {imported_count} student records "
        f"into waitlist_students; skipped {skipped_count} existing records."
    )


if __name__ == "__main__":
    main()
