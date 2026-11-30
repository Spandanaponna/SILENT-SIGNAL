
from datetime import date, timedelta
from database import connect_db


def analyze_signals():

    connection = connect_db()
    cursor = connection.cursor()

    # Consider reports from the last 7 days
    today = date.today()
    cutoff_date = today - timedelta(days=6)

    cursor.execute("SELECT DISTINCT location FROM reports")
    locations = cursor.fetchall()

    for item in locations:

        location = item["location"]

        cursor.execute(
            "SELECT * FROM reports WHERE location = ?",
            (location,)
        )

        all_reports = cursor.fetchall()

        # Filter recent reports
        reports = []

        for report in all_reports:
            report_date = date.fromisoformat(report["created_at"])

            if cutoff_date <= report_date <= today:
                reports.append(report)

        total_reports = len(reports)

        high_reports = [
            r for r in reports if r["severity"] == "High"
        ]

        categories = set(r["category"] for r in reports)
        reporter_types = set(r["reporter"] for r in reports)
        dates = set(r["created_at"] for r in reports)

        # Calculate risk score
        score = 0
        evidence = []

        if total_reports >= 3:
            score += 25
            evidence.append(
                f"{total_reports} reports received in the last 7 days"
            )

        if total_reports >= 5:
            score += 10
            evidence.append("High reporting frequency")

        if len(high_reports) >= 2:
            score += 20
            evidence.append(
                f"{len(high_reports)} high-severity reports"
            )

        if len(categories) >= 2:
            score += 15
            evidence.append(
                "Issues reported across multiple categories"
            )

        if len(reporter_types) >= 2:
            score += 10
            evidence.append(
                "Reports received from different community groups"
            )

        if len(dates) >= 3:
            score += 10
            evidence.append(
                "Reports received across multiple days"
            )

        score = min(score, 100)

        # Assign risk level
        if score >= 70:
            risk_level = "Critical"
        elif score >= 45:
            risk_level = "High"
        elif score >= 25:
            risk_level = "Moderate"
        else:
            risk_level = "Low"

        evidence_text = " | ".join(evidence)

        # Save or update alert
        cursor.execute(
            "SELECT id FROM alerts WHERE location = ?",
            (location,)
        )

        old_alert = cursor.fetchone()

        if score >= 25:

            if old_alert:
                cursor.execute("""
                    UPDATE alerts
                    SET risk_score = ?,
                        risk_level = ?,
                        evidence = ?
                    WHERE location = ?
                """, (
                    score,
                    risk_level,
                    evidence_text,
                    location
                ))

            else:
                cursor.execute("""
                    INSERT INTO alerts
                    (location, risk_score, risk_level, evidence)
                    VALUES (?, ?, ?, ?)
                """, (
                    location,
                    score,
                    risk_level,
                    evidence_text
                ))

        else:
            cursor.execute(
                "DELETE FROM alerts WHERE location = ?",
                (location,)
            )

    connection.commit()
    connection.close()

def detect_trend(reports):
    from datetime import date, timedelta

    today = date.today()
    recent_start = today - timedelta(days=2)
    previous_start = today - timedelta(days=6)

    recent = []
    previous = []

    for report in reports:
        report_date = date.fromisoformat(report["created_at"])

        if recent_start <= report_date <= today:
            recent.append(report)

        elif previous_start <= report_date < recent_start:
            previous.append(report)

    recent_score = sum(
        2 if report["severity"] == "High"
        else 1 if report["severity"] == "Medium"
        else 0.5
        for report in recent
    )

    previous_score = sum(
        2 if report["severity"] == "High"
        else 1 if report["severity"] == "Medium"
        else 0.5
        for report in previous
    )

    if recent_score > previous_score:
        return "Escalating"
    elif recent_score < previous_score:
        return "Improving"
    else:
        return "Stable"
