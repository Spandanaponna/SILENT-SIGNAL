from flask import Flask, render_template, request, jsonify
from database import connect_db, initialize_db
from detector import analyze_signals, detect_trend

app = Flask(__name__)
# Initialize database when the application starts
initialize_db()


# PUBLIC WEBSITE
@app.route("/")
def home():
    return render_template("home.html")


# INTELLIGENCE DASHBOARD
@app.route("/dashboard")
def dashboard_page():
    return render_template("index.html")



@app.route("/api/dashboard")
def dashboard():

    analyze_signals()

    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM reports ORDER BY created_at DESC")
    reports = [dict(row) for row in cursor.fetchall()]

    cursor.execute("SELECT * FROM alerts ORDER BY risk_score DESC")
    alerts = [dict(row) for row in cursor.fetchall()]

    # LOCATION-WISE RISK INTELLIGENCE
    cursor.execute("""
        SELECT location, COUNT(*) AS report_count,
               SUM(CASE WHEN severity = 'High' THEN 1 ELSE 0 END)
               AS high_severity_count
        FROM reports
        WHERE created_at >= date('now', '-6 days')
        GROUP BY location
        ORDER BY report_count DESC
    """)

    location_intelligence = [
        dict(row) for row in cursor.fetchall()
    ]


    # Detect trend for each location
    for alert in alerts:
        location_reports = [
            report for report in reports
            if report["location"] == alert["location"]
        ]

        alert["trend"] = detect_trend(location_reports)

    stats = {
        "total_reports": len(reports),
        "active_alerts": len(alerts),
        "high_severity": sum(
            1 for r in reports if r["severity"] == "High"
        ),
        "critical_alerts": sum(
            1 for a in alerts if a["risk_level"] == "Critical"
        )
    }

    connection.close()

    return jsonify({
        "reports": reports,
        "alerts": alerts,
        "location_intelligence": location_intelligence,
        "stats": stats
    })

@app.route("/api/reports", methods=["POST"])
def add_report():

    data = request.get_json()

    reporter = data.get("reporter", "").strip()
    category = data.get("category", "").strip()
    location = data.get("location", "").strip()
    description = data.get("description", "").strip()
    severity = data.get("severity", "").strip()

    if not all([reporter, category, location, description, severity]):
        return jsonify({"error": "Please fill in all fields"}), 400

    if reporter not in ["Household", "School", "Clinic"]:
        return jsonify({"error": "Invalid reporter type"}), 400

    if category not in ["Water Shortage", "Sanitation", "Water Quality"]:
        return jsonify({"error": "Invalid category"}), 400

    if severity not in ["Low", "Medium", "High"]:
        return jsonify({"error": "Invalid severity"}), 400

    if len(location) > 80 or len(description) > 500:
        return jsonify({"error": "Input is too long"}), 400

    connection = connect_db()
    cursor = connection.cursor()

    # DUPLICATE REPORT PREVENTION
    cursor.execute("""
        SELECT id FROM reports
        WHERE LOWER(location) = LOWER(?)
        AND LOWER(reporter) = LOWER(?)
        AND LOWER(category) = LOWER(?)
        AND LOWER(description) = LOWER(?)
        AND created_at = ?
    """, (
        location, reporter, category,
        description, __import__("datetime").date.today().isoformat()
    ))

    duplicate = cursor.fetchone()

    if duplicate:
        connection.close()
        return jsonify({
            "error": "A similar report already exists today."
        }), 409


    from datetime import date

    cursor.execute("""
        INSERT INTO reports
        (reporter, category, location, description, severity, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        reporter, category, location,
        description, severity, date.today().isoformat()
    ))

    connection.commit()
    connection.close()

    analyze_signals()

    return jsonify({"message": "Report submitted successfully"}), 201


@app.route("/api/alerts/<int:alert_id>/verify", methods=["POST"])
def verify_alert(alert_id):

    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE alerts
        SET status = 'Verified'
        WHERE id = ?
    """, (alert_id,))

    connection.commit()
    updated = cursor.rowcount
    connection.close()

    if updated == 0:
        return jsonify({"error": "Alert not found"}), 404

    return jsonify({"message": "Alert marked as verified"})


if __name__ == "__main__":
    analyze_signals()
    app.run(debug=True)
