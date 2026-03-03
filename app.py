from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3
import pandas as pd

app = Flask(__name__)
app.secret_key = "btech_secret_key"

# ---------------- DATABASE ----------------
def get_db():
    conn = sqlite3.connect("students.db", timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def create_table():
    conn = get_db()
    conn.execute("""
    CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        roll TEXT,
        branch TEXT,
        year TEXT,
        section TEXT
    )
    """)
    conn.commit()
    conn.close()

create_table()

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "admin123":
            session["admin"] = "admin"
            return redirect("/dashboard")
        else:
            return render_template("login.html", error="Invalid Credentials")

    return render_template("login.html")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "admin" not in session:
        return redirect("/")

    conn = get_db()

    search = request.args.get("search")
    if search:
        students = conn.execute(
            "SELECT * FROM students WHERE name LIKE ? OR roll LIKE ?",
            ('%'+search+'%', '%'+search+'%')
        ).fetchall()
    else:
        students = conn.execute("SELECT * FROM students").fetchall()

    branch_count = conn.execute(
        "SELECT branch, COUNT(*) as total FROM students GROUP BY branch"
    ).fetchall()

    year_count = conn.execute(
        "SELECT year, COUNT(*) as total FROM students GROUP BY year"
    ).fetchall()

    conn.close()

    return render_template("dashboard.html",
                           students=students,
                           branch_count=branch_count,
                           year_count=year_count)

# ---------------- ADD ----------------
@app.route("/add", methods=["POST"])
def add():
    if "admin" not in session:
        return redirect("/")

    conn = get_db()
    conn.execute(
        "INSERT INTO students (name, roll, branch, year, section) VALUES (?, ?, ?, ?, ?)",
        (request.form["name"],
         request.form["roll"],
         request.form["branch"],
         request.form["year"],
         request.form["section"])
    )
    conn.commit()
    conn.close()
    return redirect("/dashboard")

# ---------------- EDIT ----------------
@app.route("/edit/<int:id>", methods=["GET","POST"])
def edit(id):
    if "admin" not in session:
        return redirect("/")

    conn = get_db()

    if request.method == "POST":
        conn.execute("""
        UPDATE students SET
        name=?,
        roll=?,
        branch=?,
        year=?,
        section=?
        WHERE id=?
        """,
        (request.form["name"],
         request.form["roll"],
         request.form["branch"],
         request.form["year"],
         request.form["section"],
         id))
        conn.commit()
        conn.close()
        return redirect("/dashboard")

    student = conn.execute("SELECT * FROM students WHERE id=?", (id,)).fetchone()
    conn.close()
    return render_template("edit.html", student=student)

# ---------------- DELETE ----------------
@app.route("/delete/<int:id>")
def delete(id):
    if "admin" not in session:
        return redirect("/")

    conn = get_db()
    conn.execute("DELETE FROM students WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/dashboard")

# ---------------- EXCEL DOWNLOAD ----------------
@app.route("/download")
def download():
    if "admin" not in session:
        return redirect("/")

    conn = get_db()
    students = conn.execute("SELECT * FROM students").fetchall()
    conn.close()

    df = pd.DataFrame(students)
    file_path = "students.xlsx"
    df.to_excel(file_path, index=False)

    return send_file(file_path, as_attachment=True)

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)