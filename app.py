from flask import Flask, request, jsonify, render_template, session, redirect, url_for
import sqlite3

app = Flask(__name__)
app.secret_key = "hostelhub_secret_key"


# ==================================================
# DATABASE CONNECTION
# ==================================================
def get_db_connection():
    conn = sqlite3.connect("mydb.db",timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


# ==================================================
# HOME / LOGIN PAGE
# ==================================================
@app.route("/")
def home():
    return render_template("index.html")


# ==================================================
# LOGIN API
# ==================================================
@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "status": "error",
            "message": "Email and password required"
        }), 400

    conn = get_db_connection()
    user = conn.execute(
        "SELECT id, role FROM users WHERE email = ? AND password = ?",
        (email, password)
    ).fetchone()
    conn.close()

    if not user:
        return jsonify({
            "status": "error",
            "message": "Invalid email or password"
        }), 401

    session.clear()
    session["user_id"] = user["id"]
    session["role"] = user["role"]

    return jsonify({
        "status": "success",
        "role": user["role"]
    }), 200


# ==================================================
# STUDENT HOME DASHBOARD
# ==================================================
@app.route("/student/home")
def student_home():

    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("home"))

    conn = get_db_connection()

    # ================= STUDENT DETAILS =================
    student = conn.execute("""
        SELECT 
            s.id,
            s.name,
            s.register_no,
            s.department,
            s.year,
            s.room_no,
            u.email
        FROM students s
        JOIN users u ON s.user_id = u.id
        WHERE u.id = ?
    """, (session["user_id"],)).fetchone()

    if not student:
        conn.close()
        return "Student data not found", 404

    # ================= ROOM MATES =================
    room_mates = conn.execute("""
        SELECT name
        FROM students
        WHERE room_no = ?
          AND id != ?
    """, (student["room_no"], student["id"])).fetchall()

    # ================= RECENT COMPLAINT =================
    recent_complaint = conn.execute("""
        SELECT 
            c.complaint_text,
            c.status,
            c.created_at,
            s.name AS student_name
        FROM complaints c
        JOIN students s ON s.id = c.student_id
        ORDER BY c.created_at DESC
        LIMIT 1
    """).fetchone()

    # ================= 🔔 FEES DUE ALERT =================
    due = conn.execute("""
        SELECT
            (f.total_amount - f.paid_amount) AS pending_amount,
            f.due_last_date,
            f.status
        FROM fees f
        WHERE f.student_id = ?
          AND f.status != 'PAID'
          AND (f.total_amount - f.paid_amount) > 0
    """, (student["id"],)).fetchone()
    # ================= 📢 RECENT ANNOUNCEMENTS =================
    announcements = conn.execute("""
    SELECT
        a.id,
        a.title,
        a.message,
        a.created_at,
        COUNT(l.id) AS likes
    FROM announcements a
    LEFT JOIN announcement_likes l
        ON l.announcement_id = a.id
    GROUP BY a.id
    ORDER BY a.created_at DESC
    LIMIT 3
    """).fetchall()

    conn.close()

    return render_template(
        "student_home.html",
        student=student,
        room_mates=room_mates,
        recent_complaint=recent_complaint,
        due=due,
        announcements=announcements,                                 # 🔔 IMPORTANT
        page="home"
    )
# ==================================================
# STUDENT ROOMS
# ==================================================
@app.route("/student/rooms")
def student_rooms():
    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("home"))

    conn = get_db_connection()

    total_rooms = conn.execute(
        "SELECT COUNT(*) AS total FROM rooms"
    ).fetchone()["total"]

    occupied_rooms = conn.execute("""
        SELECT COUNT(DISTINCT room_no) AS occupied
        FROM students
        WHERE room_no IS NOT NULL
    """).fetchone()["occupied"]

    full_rooms = conn.execute("""
        SELECT room_no
        FROM students
        GROUP BY room_no
        HAVING COUNT(*) = 2
    """).fetchall()

    available_rooms = conn.execute("""
        SELECT r.room_no
        FROM rooms r
        LEFT JOIN students s ON r.room_no = s.room_no
        GROUP BY r.room_no
        HAVING COUNT(s.id) < 2
    """).fetchall()

    conn.close()

    return render_template(
        "student_rooms.html",
        total_rooms=total_rooms,
        occupied_rooms=occupied_rooms,
        full_rooms=full_rooms,
        available_rooms=available_rooms,
        page="rooms"
    )


# ==================================================
# ✅ STUDENT MESS MENU (ADD THIS 👇)
# ==================================================
@app.route("/student/mess")
def student_mess():
    if "user_id" not in session:
        return redirect(url_for("home"))
    
    if session.get("role") != "student":
        return redirect("/student/home")
    
    conn = get_db_connection()
    menus = conn.execute("""
        SELECT day, breakfast, lunch, snacks, dinner
        FROM mess_menu
        ORDER BY
        CASE day
            WHEN 'Monday' THEN 1
            WHEN 'Tuesday' THEN 2
            WHEN 'Wednesday' THEN 3
            WHEN 'Thursday' THEN 4
            WHEN 'Friday' THEN 5
            WHEN 'Saturday' THEN 6
            WHEN 'Sunday' THEN 7
        END
        
    """).fetchall()
    conn.close()

    return render_template(
        "student_mess.html",
        menus=menus,
        page="mess"
    )


# ==================================================
# ✅ STUDENT FEES (ADD THIS 👇)
# ==================================================
from datetime import date

@app.route("/student/fees")
def student_fees():

    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("home"))

    user_id = session["user_id"]
    today = date.today().isoformat()

    conn = get_db_connection()

    fees = conn.execute("""
        SELECT
            s.name AS student_name,
            s.department,
            s.year,
            f.total_amount AS total_fees,
            f.paid_amount AS paid,
            (f.total_amount - f.paid_amount) AS pending,
            f.status,
            f.last_paid_date,
            f.due_last_date,

            CASE
                WHEN f.status != 'PAID'
                     AND f.due_last_date IS NOT NULL
                     AND f.due_last_date <= ?
                THEN 1
                ELSE 0
            END AS due_alert

        FROM fees f
        JOIN students s ON s.id = f.student_id
        WHERE s.user_id = ?
    """, (today, user_id)).fetchone()

    conn.close()

    return render_template(
        "student_fees.html",
        fees=fees
    )
# ==================================================
# ✅ STUDENT FEES DOWNLOAD
# ==================================================

import csv
from io import StringIO
from flask import Response

@app.route("/student/fees/download")
def student_fees_download():

    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("home"))

    user_id = session["user_id"]
    conn = get_db_connection()

    fees = conn.execute("""
        SELECT
            s.name,
            s.department,
            s.year,
            f.total_amount,
            f.paid_amount,
            (f.total_amount - f.paid_amount) AS pending,
            f.status,
            f.last_paid_date,
            f.due_last_date
        FROM fees f
        JOIN students s ON s.id = f.student_id
        WHERE s.user_id = ?
    """, (user_id,)).fetchone()

    conn.close()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Name", "Department", "Year",
        "Total Fees", "Paid", "Pending",
        "Status", "Last Paid Date", "Due Date"
    ])

    writer.writerow([
        fees["name"],
        fees["department"],
        fees["year"],
        fees["total_amount"],
        fees["paid_amount"],
        fees["pending"],
        fees["status"],
        fees["last_paid_date"],
        fees["due_last_date"]
    ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=fees_details.csv"
        }
    )
# ==================================================
# STUDENTS COMPLAINT
# ==================================================


@app.route("/student/complaints", methods=["POST"])
def submit_complaints():

    # 🔐 Login + role check
    if "user_id" not in session or session.get("role") != "student":
        return jsonify({"status": "error", "message": "Unauthorized"}), 401

    data = request.get_json()
    complaint_text = data.get("complaint")

    if not complaint_text:
        return jsonify({"status": "error", "message": "Complaint is required"}), 400

    conn = get_db_connection()

    # 🔑 student_id find pannrom using user_id
    student = conn.execute(
        "SELECT id FROM students WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()

    if not student:
        conn.close()
        return jsonify({"status": "error", "message": "Student not found"}), 404

    # ✅ INSERT complaint (AUTO status + date)
    conn.execute(
        "INSERT INTO complaints (student_id, complaint_text) VALUES (?, ?)",
        (student["id"], complaint_text)
    )
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "message": "Complaint submitted"}), 200



@app.route("/student/complaints")
def view_complaints():

    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("home"))

    conn = get_db_connection()

    complaints = conn.execute("""
        SELECT
            c.complaint_text,
            s.name AS student_name,
            c.status,
            c.created_at
        FROM complaints c
        JOIN students s ON s.id = c.student_id
        ORDER BY c.created_at DESC
    """).fetchall()

    conn.close()

    return render_template("student_complaints.html", complaints=complaints)



# ==================================================
# STUDENT MESSAGE VIEW
# ==================================================


@app.route("/student/messages")
def student_messages():

    # 🔐 login + role check
    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("home"))

    conn = get_db_connection()

    # 🔑 find student_id using user_id
    student = conn.execute(
        "SELECT id FROM students WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()

    if not student:
        conn.close()
        return "Student not found", 404

    messages = conn.execute("""
        SELECT sender, message, created_at
        FROM student_messages
        WHERE student_id = ?
        ORDER BY created_at
    """, (student["id"],)).fetchall()

    conn.close()

    return render_template(
        "student_messages.html",
        messages=messages
    )

# ==================================================
# STUDENT SEND MESSAGE
# ==================================================

@app.route("/student/messages/send", methods=["POST"])
def send_student_message():

    if "user_id" not in session or session.get("role") != "student":
        return jsonify({"status": "error"}), 401

    data = request.get_json()
    text = data.get("message")

    if not text or not text.strip():
        return jsonify({"status": "error", "message": "Empty message"}), 400

    conn = get_db_connection()

    student = conn.execute(
        "SELECT id FROM students WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()

    conn.execute("""
        INSERT INTO student_messages (student_id, sender, message)
        VALUES (?, 'student', ?)
    """, (student["id"], text))

    conn.commit()
    conn.close()

    return jsonify({"status": "success"})

# ==================================================
# STUDENT ANNOUNCEMENT VIEW
# ==================================================
@app.route("/student/announcements")
def student_announcements():

    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("home"))

    student_id = session["user_id"]
    conn = get_db_connection()

    announcements = conn.execute("""
        SELECT
            a.id,
            a.title,
            a.message,
            a.created_at,

            -- total likes
            COUNT(l.id) AS likes,

            -- did THIS student like?
            SUM(
                CASE WHEN l.student_id = ? THEN 1 ELSE 0 END
            ) AS liked
        FROM announcements a
        LEFT JOIN announcement_likes l
            ON l.announcement_id = a.id
        GROUP BY a.id
        ORDER BY a.created_at DESC
    """, (student_id,)).fetchall()

    conn.close()

    return render_template(
        "student_announcements.html",
        announcements=announcements
    )
# ==================================================
# STUDENT ANNOUNCEMENT LIKE
# ==================================================
@app.route("/student/announcements/<int:announcement_id>/like", methods=["POST"])
def like_announcement(announcement_id):

    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("home"))

    student_id = session["user_id"]
    conn = get_db_connection()

    # insert only if not already liked
    conn.execute("""
        INSERT OR IGNORE INTO announcement_likes
        (announcement_id, student_id)
        VALUES (?, ?)
    """, (announcement_id, student_id))

    conn.commit()
    conn.close()

    return redirect(url_for("student_announcements"))
# ==================================================
# STUDENT ANNOUNCEMENT UNLIKE
# ==================================================
@app.route("/student/announcements/<int:announcement_id>/unlike", methods=["POST"])
def unlike_announcement(announcement_id):

    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("home"))

    student_id = session["user_id"]
    conn = get_db_connection()

    conn.execute("""
        DELETE FROM announcement_likes
        WHERE announcement_id = ?
        AND student_id = ?
    """, (announcement_id, student_id))

    conn.commit()
    conn.close()

    return redirect(url_for("student_announcements"))
# ==================================================
# ADMIN DASHBOARD
# ==================================================
# @app.route("/admin/home")
# def admin_home():
#     if "user_id" not in session or session.get("role") != "admin":
#         return redirect(url_for("home"))

#     return render_template("admin_home.html")

@app.route("/admin/home")
def admin_home():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    total_students = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    today_complaints = conn.execute("""
        SELECT
            s.name AS student_name,
            c.complaint_text,
            c.status,
            c.created_at
        FROM complaints c
        JOIN students s ON s.id = c.student_id
        WHERE DATE(c.created_at) = DATE('now')
        ORDER BY c.created_at DESC
    """).fetchall()

    today_fees = conn.execute("""
        SELECT
            s.name AS student_name,
            f.paid_amount,
            f.last_paid_date
        FROM fees f
        JOIN students s ON s.id = f.student_id
        WHERE DATE(f.last_paid_date) = DATE('now')
    """).fetchall()

    messages_count = conn.execute(
        "SELECT COUNT(*) FROM student_messages"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "admin_home.html",
        admin_name=session.get("username", "Admin"),
        total_students=total_students,
        today_complaints=today_complaints,
        today_fees=today_fees,
        messages_count=messages_count,
        page="home"
    )

# ===============================
# ADMIN - VIEW ALL STUDENTS
# ===============================
@app.route("/admin/students")
def admin_students():
    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    students = conn.execute("""
        SELECT
            s.id,
            s.name,
            s.register_no,
            s.room_no,
            s.department,
            s.year,
            u.email
        FROM students s
        JOIN users u ON s.user_id = u.id
        ORDER BY s.room_no
    """).fetchall()

    conn.close()

    return render_template(
        "admin_students.html",
        students=students
    )

# ADMIN - EDIT STUDENT
# ===============================
@app.route("/admin/students/edit/<int:student_id>", methods=["POST"])
def admin_edit_student(student_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    name = request.form["name"]
    register_no = request.form["register_no"]
    department = request.form["department"]
    year = request.form["year"]
    room_no = request.form["room_no"]
    email = request.form["email"]
    password = request.form.get("password")

    conn = get_db_connection()

    # get user_id
    user_id = conn.execute(
        "SELECT user_id FROM students WHERE id=?",
        (student_id,)
    ).fetchone()["user_id"]

    # update students
    conn.execute("""
        UPDATE students
        SET name=?, register_no=?, department=?, year=?, room_no=?
        WHERE id=?
    """, (name, register_no, department, year, room_no, student_id))

    # update users
    if password.strip():
        conn.execute("""
            UPDATE users SET email=?, password=? WHERE id=?
        """, (email, password, user_id))
    else:
        conn.execute("""
            UPDATE users SET email=? WHERE id=?
        """, (email, user_id))

    conn.commit()
    conn.close()

    return redirect(url_for("admin_students"))



# ADMIN - ADD STUDENT
# ===============================
from werkzeug.security import generate_password_hash

@app.route("/admin/students/add", methods=["POST"])
def admin_add_student():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    name = request.form["name"]
    register_no = request.form["register_no"]
    email = request.form["email"]
    password = request.form["password"]
    department = request.form["department"]
    year = request.form["year"]
    room_no = request.form["room_no"]

    conn = get_db_connection()

    # 1️⃣ users table
    cur = conn.execute("""
        INSERT INTO users (email, password, role)
        VALUES (?, ?, 'student')
    """, (email, password))
    user_id = cur.lastrowid

    # 2️⃣ students table
    cur = conn.execute("""
        INSERT INTO students (
            user_id, name, register_no, department, year, room_no
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, name, register_no, department, year, room_no))
    student_id = cur.lastrowid

    # 3️⃣ DEFAULT FEES AUTO CREATE  ✅ THIS IS IMPORTANT
    conn.execute("""
        INSERT INTO fees (
            student_id,
            total_amount,
            paid_amount,
            status
        )
        VALUES (?, ?, ?, ?)
    """, (
        student_id,
        50000,
        0,
        'PENDING'
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("admin_students"))

# ===============================
# ADMIN - ROOMS PAGE
# ===============================
@app.route("/admin/rooms")
def admin_rooms():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    rooms = conn.execute("""
        SELECT
            r.room_no,
            2 AS capacity,
            COUNT(s.id) AS occupied,
            GROUP_CONCAT(s.name, ', ') AS students
        FROM rooms r
        LEFT JOIN students s ON r.room_no = s.room_no
        GROUP BY r.room_no
        ORDER BY r.room_no
    """).fetchall()

    conn.close()

    rooms_data = []

    for r in rooms:
        if r["occupied"] == 0:
            status = "VACANT"
        elif r["occupied"] == 1:
            status = "PARTIAL"
        else:
            status = "OCCUPIED"

        rooms_data.append({
            "room_no": r["room_no"],
            "capacity": r["capacity"],
            "occupied": r["occupied"],
            "status": status,
            "students": r["students"] or "—"
        })

    return render_template(
        "admin_rooms.html",
        rooms=rooms_data
    )

# ==================================================
# ADMIN MESS MENU 
# ==================================================

@app.route("/admin/mess")
def admin_mess():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()
    menus = conn.execute("""
        SELECT * FROM mess_menu
        ORDER BY
        CASE day
            WHEN 'Monday' THEN 1
            WHEN 'Tuesday' THEN 2
            WHEN 'Wednesday' THEN 3
            WHEN 'Thursday' THEN 4
            WHEN 'Friday' THEN 5
            WHEN 'Saturday' THEN 6
            WHEN 'Sunday' THEN 7
        END
    """).fetchall()
    conn.close()

    return render_template(
        "admin_mess.html",
        menus=menus,
        page="mess"
    )



# ==================================================
# ADMIN MESS MENU ADD AND EDIT
# ==================================================
@app.route("/admin/mess/add", methods=["POST"])
def admin_add_mess():

    if "user_id" not in session: 
        return redirect(url_for("home"))
    
    if session.get("role") != "admin":
        return redirect("/admin/home")
    
    day = request.form["day"]
    breakfast = request.form["breakfast"]
    lunch = request.form["lunch"]
    snacks = request.form["snacks"]
    dinner = request.form["dinner"]

    conn = get_db_connection()

    existing = conn.execute(
        "SELECT id FROM mess_menu WHERE day = ?",
        (day,)
    ).fetchone()

    if existing:
        conn.execute("""
            UPDATE mess_menu
            SET breakfast=?, lunch=?, snacks=?, dinner=?
            WHERE day=?
        """, (breakfast, lunch, snacks, dinner, day))
    else:
        conn.execute("""
            INSERT INTO mess_menu (day, breakfast, lunch, snacks, dinner)
            VALUES (?, ?, ?, ?, ?)
        """, (day, breakfast, lunch, snacks, dinner))

    conn.commit()
    conn.close()

    return redirect(url_for("admin_mess"))



@app.route("/admin/mess/edit/<int:menu_id>", methods=["POST"])
def admin_edit_mess(menu_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    breakfast = request.form["breakfast"]
    lunch = request.form["lunch"]
    snacks = request.form["snacks"]
    dinner = request.form["dinner"]

    conn = get_db_connection()
    conn.execute("""
        UPDATE mess_menu
        SET breakfast = ?, lunch = ?, snacks = ?, dinner = ?
        WHERE id = ?
    """, (breakfast, lunch, snacks, dinner, menu_id))

    conn.commit()
    conn.close()

    return redirect(url_for("admin_mess"))

# ==================================================
# ADMIN FEES VIEW AND EDIT
# ==================================================
# ================= ADMIN FEES LIST =================
@app.route("/admin/fees")
def admin_fees():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    fees = conn.execute("""
        SELECT 
            f.id,
            s.name AS student_name,
            s.department,
            s.year,
            f.total_amount,
            f.paid_amount,
            (f.total_amount - f.paid_amount) AS pending_amount,
            f.status,
            f.last_paid_date,
            f.due_last_date
        FROM fees f
        JOIN students s ON s.id = f.student_id
        ORDER BY s.name
    """).fetchall()

    conn.close()

    return render_template("admin_fees.html", fees=fees)


# ================= UPDATE FEES =================
@app.route("/admin/fees/update/<int:fee_id>", methods=["POST"])
def admin_update_fees(fee_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    total_amount = request.form["total_amount"]
    paid_amount = request.form["paid_amount"]
    status = request.form["status"]
    last_paid_date = request.form.get("last_paid_date")
    due_last_date = request.form.get("due_last_date")

    conn = get_db_connection()
    conn.execute("""
        UPDATE fees
        SET total_amount = ?,
            paid_amount = ?,
            status = ?,
            last_paid_date = ?,
            due_last_date = ?
        WHERE id = ?
    """, (
        total_amount,
        paid_amount,
        status,
        last_paid_date,
        due_last_date,
        fee_id
    ))
    conn.commit()
    conn.close()

    return redirect(url_for("admin_fees"))


# ================= EXPORT CSV =================
from flask import Response

@app.route("/admin/fees/export")
def export_fees_csv():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    data = conn.execute("""
        SELECT 
            s.name,
            s.department,
            s.year,
            f.total_amount,
            f.paid_amount,
            (f.total_amount - f.paid_amount) AS pending,
            f.status,
            IFNULL(f.last_paid_date,''),
            IFNULL(f.due_last_date,'')
        FROM fees f
        JOIN students s ON s.id = f.student_id
        ORDER BY s.name
    """).fetchall()

    conn.close()

    def generate():
        yield "Name,Department,Year,Total,Paid,Pending,Status,Last Paid,Due Date\n"
        for r in data:
            yield f"{r[0]},{r[1]},{r[2]},{r[3]},{r[4]},{r[5]},{r[6]},{r[7]},{r[8]}\n"

    return Response(
        generate(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=fees.csv"}
    )

# ==================================================
# ADMIN ATTENDANCE
# ==================================================
@app.route("/admin/attendance", methods=["GET"])
def admin_attendance():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    selected_date = request.args.get("date")
    room_no = request.args.get("room")

    conn = get_db_connection()

    # Default today
    if not selected_date:
        from datetime import date
        selected_date = date.today().isoformat()

    students = conn.execute("""
        SELECT 
            s.id,
            s.name,
            s.department,
            s.year,
            s.room_no,
            IFNULL(a.status, '') AS status
        FROM students s
        LEFT JOIN attendance a
            ON a.student_id = s.id
           AND a.date = ?
        WHERE (? IS NULL OR s.room_no = ?)
        ORDER BY s.room_no, s.name
    """, (selected_date, room_no, room_no)).fetchall()

    conn.close()

    return render_template(
        "admin_attendance.html",
        students=students,
        selected_date=selected_date,
        room_no=room_no
    )




@app.route("/admin/attendance/save", methods=["POST"])
def save_attendance():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    date = request.form.get("date")
    if not date:
        return redirect(url_for("admin_attendance"))

    statuses = request.form.to_dict()
    conn = get_db_connection()

    for key, value in statuses.items():
        if key.startswith("student_") and value in ("PRESENT", "ABSENT"):

            student_id = int(key.split("_")[1])

            already_saved = conn.execute("""
                SELECT 1 FROM attendance
                WHERE student_id = ? AND date = ?
            """, (student_id, date)).fetchone()

            if already_saved:
                continue

            conn.execute("""
                INSERT INTO attendance (student_id, date, status)
                VALUES (?, ?, ?)
            """, (student_id, date, value))

    conn.commit()
    conn.close()

    return redirect(url_for("admin_attendance", date=date))


# ADMIN ATTENDANCE EXPORT
# ==================================================


import csv
from flask import Response

@app.route("/admin/attendance/export")
def export_attendance_csv():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    data = conn.execute("""
        SELECT
            s.name,
            s.room_no,
            a.date,
            a.status
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        ORDER BY a.date DESC
    """).fetchall()

    conn.close()

    def generate():
        yield "Name,Room,Date,Status\n"
        for row in data:
            yield f"{row['name']},{row['room_no']},{row['date']},{row['status']}\n"

    return Response(
        generate(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment;filename=attendance.csv"
        }
    )
# ==================================================
# ADMIN COMPLAINTS
# ==================================================

@app.route("/admin/complaints")
def admin_complaints():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    complaints = conn.execute("""
        SELECT
            c.id,
            s.name AS student_name,
            c.complaint_text,
            c.status,
            c.created_at
        FROM complaints c
        JOIN students s ON s.id = c.student_id
        ORDER BY c.created_at DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin_complaints.html",
        complaints=complaints
    )




@app.route("/admin/complaints/update/<int:complaint_id>", methods=["POST"])
def admin_update_complaint(complaint_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    status = request.form["status"]

    conn = get_db_connection()
    conn.execute("""
        UPDATE complaints
        SET status = ?
        WHERE id = ?
    """, (status, complaint_id))

    conn.commit()
    conn.close()

    return redirect(url_for("admin_complaints"))


 #==================================================
# ADMIN MESSAGE
# ==================================================
@app.route("/admin/messages", defaults={"student_id": None}, methods=["GET", "POST"])
@app.route("/admin/messages/<int:student_id>", methods=["GET", "POST"])
def admin_messages(student_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    # 🔹 LEFT SIDE CHAT LIST (ALL students with or without messages)
    chats = conn.execute("""
        SELECT
            s.id AS student_id,
            s.name AS student_name,
            (
                SELECT message
                FROM student_messages
                WHERE student_id = s.id
                ORDER BY created_at DESC
                LIMIT 1
            ) AS last_message,
            (
                SELECT created_at
                FROM student_messages
                WHERE student_id = s.id
                ORDER BY created_at DESC
                LIMIT 1
            ) AS last_time
        FROM students s
        ORDER BY last_time DESC NULLS LAST
    """).fetchall()

    student = None
    messages = []

    # 🔹 RIGHT SIDE CHAT
    if student_id:

        if request.method == "POST":
            msg = request.form["message"]

            conn.execute("""
                INSERT INTO student_messages (student_id, sender, message)
                VALUES (?, 'admin', ?)
            """, (student_id, msg))
            conn.commit()

        messages = conn.execute("""
            SELECT sender, message, created_at
            FROM student_messages
            WHERE student_id = ?
            ORDER BY created_at
        """, (student_id,)).fetchall()

        student = conn.execute("""
            SELECT id, name FROM students WHERE id = ?
        """, (student_id,)).fetchone()

    conn.close()

    return render_template(
        "admin_messages.html",
        chats=chats,
        student=student,
        messages=messages,
        active_student_id=student_id
    )
# ==================================================
# ADMIN  ANNOUNCEMENT
# ==================================================


@app.route("/admin/announcements", methods=["GET", "POST"])
def admin_announcements():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    # ➕ NEW ANNOUNCEMENT
    if request.method == "POST":
        title = request.form["title"]
        message = request.form["message"]

        conn.execute("""
            INSERT INTO announcements (title, message)
            VALUES (?, ?)
        """, (title, message))
        conn.commit()

    # 📋 ANNOUNCEMENT LIST + LIKE COUNT
    announcements = conn.execute("""
        SELECT
            a.id,
            a.title,
            a.message,
            a.created_at,
            COUNT(l.id) AS likes
        FROM announcements a
        LEFT JOIN announcement_likes l
            ON l.announcement_id = a.id
        GROUP BY a.id
        ORDER BY a.created_at DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin_announcements.html",
        announcements=announcements
    )

# ==================================================
# ADMIN LIKE VIEW ANNOUNCEMENT
# ==================================================
@app.route("/admin/announcements/<int:announcement_id>/likes")
def admin_announcement_likes(announcement_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()

    likes = conn.execute("""
        SELECT
            s.name,
            s.department,
            s.year,
            s.room_no,
            l.created_at
        FROM announcement_likes l
        JOIN students s ON s.id = l.student_id
        WHERE l.announcement_id = ?
        ORDER BY l.created_at
    """, (announcement_id,)).fetchall()

    conn.close()

    return render_template(
        "admin_announcement_likes.html",
        likes=likes
    )
# ==================================================
# LOGOUT
# ==================================================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ==================================================
# RUN SERVER
# ==================================================
if __name__ == "__main__":
    app.run(debug=True)


