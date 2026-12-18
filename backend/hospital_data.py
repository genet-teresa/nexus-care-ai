"""Local demo registry for the NEXUS Hospital Assistant project."""
import os
import sqlite3
from contextlib import closing


DB_PATH = os.path.join(os.path.dirname(__file__), "hospital_demo.db")


def connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize():
    with closing(connect()) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                age INTEGER NOT NULL,
                department TEXT NOT NULL,
                visit_reason TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS doctors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL UNIQUE,
                department TEXT NOT NULL,
                availability TEXT NOT NULL CHECK (availability IN ('Available', 'Unavailable'))
            );
        """)
        db.execute("""INSERT OR IGNORE INTO doctors(full_name, department, availability)
                      VALUES ('Dr. Amina Hassan', 'General Medicine', 'Available'),
                             ('Dr. Daniel Bekele', 'Pediatrics', 'Available'),
                             ('Dr. Sara Tadesse', 'Cardiology', 'Unavailable')""")
        db.commit()


def register_patient(full_name, age, department, visit_reason):
    with closing(connect()) as db:
        cursor = db.execute(
            "INSERT INTO patients(full_name, age, department, visit_reason) VALUES (?, ?, ?, ?)",
            (full_name, age, department, visit_reason),
        )
        db.commit()
        return dict(db.execute("SELECT * FROM patients WHERE id = ?", (cursor.lastrowid,)).fetchone())


def get_patient(patient_id):
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        return dict(row) if row else None


def count_patients():
    with closing(connect()) as db:
        return db.execute("SELECT COUNT(*) FROM patients").fetchone()[0]


def list_doctors():
    with closing(connect()) as db:
        return [dict(row) for row in db.execute("SELECT * FROM doctors ORDER BY department, full_name")]


def set_doctor_availability(doctor_id, availability):
    with closing(connect()) as db:
        cursor = db.execute("UPDATE doctors SET availability = ? WHERE id = ?", (availability, doctor_id))
        db.commit()
        row = db.execute("SELECT * FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
        return dict(row) if cursor.rowcount and row else None
