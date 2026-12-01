import sqlite3
import os

DATABASE = "/tmp/silent_signal.db" if os.environ.get("VERCEL") else "silent_signal.db"


def connect_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_db():
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporter TEXT NOT NULL,
            category TEXT NOT NULL,
            location TEXT NOT NULL,
            description TEXT NOT NULL,
            severity TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT UNIQUE NOT NULL,
            risk_score INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            evidence TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM reports")
    count = cursor.fetchone()[0]

    if count == 0:
        sample_reports = [
            ("Household", "Water Shortage", "Greenfield",
             "No water supply for two consecutive days", "High", "2026-11-24"),

            ("Household", "Water Shortage", "Greenfield",
             "Water pressure has dropped", "Medium", "2026-11-25"),

            ("School", "Sanitation", "Greenfield",
             "Water storage running low", "High", "2026-11-26"),

            ("Clinic", "Water Quality", "Greenfield",
             "Concerns about available water", "High", "2026-11-28"),

            ("Household", "Water Shortage", "Greenfield",
             "No water supply since yesterday", "High", "2026-11-29")
        ]

        cursor.executemany("""
            INSERT INTO reports
            (reporter, category, location, description, severity, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, sample_reports)

    connection.commit()
    connection.close()