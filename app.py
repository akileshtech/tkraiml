import hmac
import os

from flask import Flask, jsonify, render_template, request
import mysql.connector

app = Flask(__name__)


def setting(name, default=None):
    # Accepts TIDB_USER or DB_USER, and so on
    return os.environ.get("TIDB_" + name) or os.environ.get("DB_" + name) or default


def get_db_connection():
    missing = [n for n in ("USER", "PASSWORD") if not setting(n)]
    if missing:
        raise RuntimeError(
            "Render has no value for: " + ", ".join("DB_" + n for n in missing)
        )

    return mysql.connector.connect(
        host=setting("HOST", "gateway01.ap-northeast-1.prod.aws.tidbcloud.com"),
        port=int(setting("PORT", "4000")),
        user=setting("USER"),
        # akilesh** : do NOT type the password here. Keep it in Render
        password=setting("PASSWORD"),
        database=os.environ.get("TIDB_DATABASE") or os.environ.get("DB_NAME") or "tkrc",
        ssl_disabled=False,
        connection_timeout=15,
    )


def first_value(row, *keys):
    # Unlike "a or b", this keeps a mark of 0
    for key in keys:
        if row.get(key) is not None:
            return row[key]
    return None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/test-db")
def test_db():
    conn = None
    try:
        conn = get_db_connection()
        return jsonify(success=True, message="TiDB Cloud connected successfully!")
    except Exception as error:
        app.logger.exception("Database connection error")
        return jsonify(success=False, error=str(error)), 500
    finally:
        if conn:
            conn.close()


@app.route("/api/portal-data")
def portal_data():
    # The viewing password is stored in Render as PORTAL_PASSWORD
    expected = os.environ.get("PORTAL_PASSWORD", "")
    given = request.headers.get("X-Portal-Password", "")
    if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
        return jsonify(success=False, error="Wrong password"), 401

    htno = request.args.get("htno", "").strip().upper()
    if not htno:
        return jsonify(success=False, error="Hall ticket number is required"), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True, buffered=True)

        cursor.execute("SELECT * FROM students WHERE htno = %s", (htno,))
        student = cursor.fetchone()
        if not student:
            return jsonify(success=False, error="Student not found"), 404

        cursor.execute("SELECT * FROM subject_results WHERE htno = %s", (htno,))

        data = []
        for row in cursor.fetchall():
            marks = first_value(row, "marks", "final_marks")
            max_marks = row.get("max_marks")
            data.append({
                "roll_number": student.get("htno"),
                "student_name": student.get("student_name"),
                "branch": student.get("branch"),
                "semester": first_value(row, "semester_name", "semester")
                or student.get("current_sem_label"),
                "subject": first_value(row, "subject_name", "subject"),
                "marks": None if marks is None else str(marks),
                "max_marks": None if max_marks is None else str(max_marks),
                "grade": first_value(row, "final_grade", "grade"),
            })

        return jsonify(success=True, data=data, total=len(data))
    except Exception as error:
        app.logger.exception("Portal API error")
        return jsonify(success=False, error=str(error)), 500
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
