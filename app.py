from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime, timedelta
import os

import database
from face_engine import (
    generate_student_embedding,
    recognize_face,
    save_incremental_embedding
)


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)

app.secret_key = "smart-attendance-secret-key"

# Initialize database
database.init_db()


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():
    return render_template("index.html")


# =========================================================
# ADMIN LOGIN
# =========================================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        conn = database.get_db()

        admin = conn.execute(
            """
            SELECT *
            FROM admins
            WHERE username = ?
            AND password = ?
            """,
            (username, password)
        ).fetchone()

        conn.close()

        if admin:

            session["admin"] = admin["username"]

            return redirect(
                url_for("admin_dashboard")
            )

        return render_template(
            "login.html",
            error="Invalid username or password"
        )

    return render_template("login.html")


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.route("/admin/dashboard")
def admin_dashboard():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = database.get_db()

    students = conn.execute(
        "SELECT COUNT(*) AS count FROM students"
    ).fetchone()["count"]

    teachers = conn.execute(
        "SELECT COUNT(*) AS count FROM teachers"
    ).fetchone()["count"]

    courses = conn.execute(
        "SELECT COUNT(*) AS count FROM courses"
    ).fetchone()["count"]

    conn.close()

    return render_template(
        "admin_dashboard.html",
        students=students,
        teachers=teachers,
        courses=courses
    )


# =========================================================
# ADMIN LOGOUT
# =========================================================

@app.route("/admin/logout")
def admin_logout():

    session.clear()

    return redirect(
        url_for("admin_login")
    )


# =========================================================
# STUDENTS
# =========================================================

@app.route("/admin/students")
def students():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = database.get_db()

    students = conn.execute(
        """
        SELECT *
        FROM students
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "students.html",
        students=students
    )


# =========================================================
# ADD STUDENT
# =========================================================

@app.route("/admin/students/add", methods=["GET", "POST"])
def add_student():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        student_id = request.form["student_id"].strip()
        name = request.form["name"].strip()
        year = request.form["year"]
        semester = request.form["semester"]
        branch = request.form["branch"]
        division = request.form["division"].strip()

        conn = database.get_db()

        try:

            conn.execute(
                """
                INSERT INTO students
                (
                    student_id,
                    name,
                    year,
                    semester,
                    branch,
                    division
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    student_id,
                    name,
                    year,
                    semester,
                    branch,
                    division
                )
            )

            conn.commit()

        except Exception as e:

            conn.close()

            return render_template(
                "add_student.html",
                error=f"Could not add student: {e}"
            )

        conn.close()

        return redirect(
            url_for("students")
        )

    return render_template(
        "add_student.html"
    )


# =========================================================
# TEACHERS
# =========================================================

@app.route("/admin/teachers")
def teachers():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = database.get_db()

    teachers = conn.execute(
        """
        SELECT *
        FROM teachers
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "teachers.html",
        teachers=teachers
    )


# =========================================================
# ADD TEACHER
# =========================================================

@app.route("/admin/teachers/add", methods=["GET", "POST"])
def add_teacher():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        teacher_id = request.form["teacher_id"].strip()
        name = request.form["name"].strip()
        username = request.form["username"].strip()
        password = request.form["password"]

        conn = database.get_db()

        try:

            conn.execute(
                """
                INSERT INTO teachers
                (
                    teacher_id,
                    name,
                    username,
                    password
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    teacher_id,
                    name,
                    username,
                    password
                )
            )

            conn.commit()

        except Exception as e:

            conn.close()

            return render_template(
                "add_teacher.html",
                error=f"Could not add teacher: {e}"
            )

        conn.close()

        return redirect(
            url_for("teachers")
        )

    return render_template(
        "add_teacher.html"
    )


# =========================================================
# COURSES
# =========================================================

@app.route("/admin/courses")
def courses():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = database.get_db()

    courses = conn.execute(
        """
        SELECT *
        FROM courses
        ORDER BY id DESC
        """
    ).fetchall()

    teachers = conn.execute(
        """
        SELECT *
        FROM teachers
        ORDER BY name
        """
    ).fetchall()

    assignments = conn.execute(
        """
        SELECT
            teacher_assignments.id,
            teachers.name AS teacher_name,
            teachers.teacher_id,
            courses.course_code,
            courses.course_name

        FROM teacher_assignments

        JOIN teachers
            ON teachers.id =
               teacher_assignments.teacher_id

        JOIN courses
            ON courses.id =
               teacher_assignments.course_id

        ORDER BY teacher_assignments.id DESC
        """
    ).fetchall()

    error = session.pop("course_error", None)

    return render_template(
        "courses.html",
        courses=courses,
        teachers=teachers,
        assignments=assignments,
        error=error
    )


# =========================================================
# ADD COURSE
# =========================================================

@app.route("/admin/courses/add", methods=["POST"])
def add_course():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    course_code = request.form["course_code"].strip().upper()
    course_name = request.form["course_name"].strip()
    year = request.form["year"]
    semester = request.form["semester"]
    branch = request.form["branch"]

    conn = database.get_db()

    try:

        conn.execute(
            """
            INSERT INTO courses
            (
                course_code,
                course_name,
                year,
                semester,
                branch
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                course_code,
                course_name,
                year,
                semester,
                branch
            )
        )

        conn.commit()

    except Exception as e:

        conn.close()
        err_msg = (
            f"Course code '{course_code}' already exists."
            if "UNIQUE constraint" in str(e)
            else f"Error adding course: {e}"
        )
        session["course_error"] = err_msg

        return redirect(
            url_for("courses")
        )

    conn.close()

    return redirect(
        url_for("courses")
    )


# =========================================================
# ASSIGN COURSE TO TEACHER
# =========================================================

@app.route("/admin/assign-course", methods=["POST"])
def assign_course():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    teacher_id = request.form["teacher_id"]
    course_id = request.form["course_id"]

    conn = database.get_db()

    try:

        conn.execute(
            """
            INSERT INTO teacher_assignments
            (
                teacher_id,
                course_id
            )
            VALUES (?, ?)
            """,
            (
                teacher_id,
                course_id
            )
        )

        conn.commit()

    except Exception as e:

        conn.close()
        err_msg = (
            "This course is already assigned to this teacher."
            if "UNIQUE constraint" in str(e)
            else f"Error assigning course: {e}"
        )
        session["course_error"] = err_msg

        return redirect(
            url_for("courses")
        )

    conn.close()

    return redirect(
        url_for("courses")
    )


# =========================================================
# TIMETABLE
# =========================================================

@app.route("/admin/schedule")
def schedule():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = database.get_db()

    schedules = conn.execute(
        """
        SELECT

            class_schedule.id,
            class_schedule.day,
            class_schedule.start_time,
            class_schedule.end_time,
            class_schedule.attendance_window,

            teachers.name AS teacher_name,
            teachers.teacher_id,

            courses.course_code,
            courses.course_name,
            courses.year,
            courses.semester,
            courses.branch

        FROM class_schedule

        JOIN teachers
            ON teachers.id =
               class_schedule.teacher_id

        JOIN courses
            ON courses.id =
               class_schedule.course_id

        ORDER BY

            CASE class_schedule.day

                WHEN 'Monday' THEN 1
                WHEN 'Tuesday' THEN 2
                WHEN 'Wednesday' THEN 3
                WHEN 'Thursday' THEN 4
                WHEN 'Friday' THEN 5
                WHEN 'Saturday' THEN 6
                WHEN 'Sunday' THEN 7

            END,

            class_schedule.start_time
        """
    ).fetchall()

    teachers = conn.execute(
        """
        SELECT *
        FROM teachers
        ORDER BY name
        """
    ).fetchall()

    courses = conn.execute(
        """
        SELECT *
        FROM courses
        ORDER BY
            year,
            semester,
            course_code
        """
    ).fetchall()

    conn.close()

    error = session.pop("schedule_error", None)

    return render_template(
        "schedule.html",
        schedules=schedules,
        teachers=teachers,
        courses=courses,
        error=error
    )


# =========================================================
# ADD TIMETABLE ENTRY
# =========================================================

@app.route("/admin/schedule/add", methods=["POST"])
def add_schedule():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    teacher_id = request.form["teacher_id"]
    course_id = request.form["course_id"]
    day = request.form["day"]
    start_time = request.form["start_time"]
    end_time = request.form["end_time"]
    attendance_window = request.form["attendance_window"]

    # Validate time
    try:

        start = datetime.strptime(
            start_time,
            "%H:%M"
        )

        end = datetime.strptime(
            end_time,
            "%H:%M"
        )

        if start >= end:
            session["schedule_error"] = "Error: End time must be after start time."
            return redirect(url_for("schedule"))

    except ValueError:
        session["schedule_error"] = "Error: Invalid time format."
        return redirect(url_for("schedule"))

    conn = database.get_db()

    try:

        conn.execute(
            """
            INSERT INTO class_schedule
            (
                course_id,
                teacher_id,
                day,
                start_time,
                end_time,
                attendance_window
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                course_id,
                teacher_id,
                day,
                start_time,
                end_time,
                attendance_window
            )
        )

        conn.commit()

    except Exception as e:

        conn.close()
        session["schedule_error"] = f"Error creating class schedule: {e}"
        return redirect(url_for("schedule"))

    conn.close()

    return redirect(
        url_for("schedule")
    )


# =========================================================
# TEACHER LOGIN
# =========================================================

@app.route("/teacher/login", methods=["GET", "POST"])
def teacher_login():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        conn = database.get_db()

        teacher = conn.execute(
            """
            SELECT *
            FROM teachers
            WHERE username = ?
            AND password = ?
            """,
            (
                username,
                password
            )
        ).fetchone()

        conn.close()

        if teacher:

            session["teacher_id"] = teacher["id"]
            session["teacher_name"] = teacher["name"]
            session["teacher_login"] = teacher["username"]

            return redirect(
                url_for("teacher_dashboard")
            )

        return render_template(
            "teacher_login.html",
            error="Invalid username or password"
        )

    return render_template(
        "teacher_login.html"
    )


# =========================================================
# TEACHER DASHBOARD
# =========================================================

@app.route("/teacher/dashboard")
def teacher_dashboard():

    if "teacher_id" not in session:
        return redirect(url_for("teacher_login"))

    teacher_id = session["teacher_id"]

    today = datetime.now().strftime("%A")

    conn = database.get_db()

    classes = conn.execute(
        """
        SELECT

            class_schedule.id AS schedule_id,
            class_schedule.day,
            class_schedule.start_time,
            class_schedule.end_time,
            class_schedule.attendance_window,

            courses.course_code,
            courses.course_name,
            courses.year,
            courses.semester,
            courses.branch

        FROM class_schedule

        JOIN courses
            ON courses.id =
               class_schedule.course_id

        WHERE class_schedule.teacher_id = ?
        AND class_schedule.day = ?

        ORDER BY class_schedule.start_time
        """,
        (
            teacher_id,
            today
        )
    ).fetchall()

    conn.close()

    return render_template(
        "teacher_dashboard.html",
        teacher_name=session["teacher_name"],
        classes=classes,
        today=today
    )


# =========================================================
# TEACHER MY CLASSES
# =========================================================

@app.route("/teacher/classes")
def teacher_classes():

    if "teacher_id" not in session:
        return redirect(url_for("teacher_login"))

    teacher_id = session["teacher_id"]
    today = datetime.now().strftime("%A")

    conn = database.get_db()

    # All scheduled classes across all days
    schedules = conn.execute(
        """
        SELECT
            class_schedule.id AS schedule_id,
            class_schedule.day,
            class_schedule.start_time,
            class_schedule.end_time,
            class_schedule.attendance_window,
            courses.course_code,
            courses.course_name,
            courses.year,
            courses.semester,
            courses.branch
        FROM class_schedule
        JOIN courses
            ON courses.id = class_schedule.course_id
        WHERE class_schedule.teacher_id = ?
        ORDER BY
            CASE class_schedule.day
                WHEN 'Monday' THEN 1
                WHEN 'Tuesday' THEN 2
                WHEN 'Wednesday' THEN 3
                WHEN 'Thursday' THEN 4
                WHEN 'Friday' THEN 5
                WHEN 'Saturday' THEN 6
                WHEN 'Sunday' THEN 7
            END,
            class_schedule.start_time
        """,
        (teacher_id,)
    ).fetchall()

    # All assigned courses
    assigned_courses = conn.execute(
        """
        SELECT
            courses.*
        FROM teacher_assignments
        JOIN courses
            ON courses.id = teacher_assignments.course_id
        WHERE teacher_assignments.teacher_id = ?
        ORDER BY courses.course_code
        """,
        (teacher_id,)
    ).fetchall()

    conn.close()

    return render_template(
        "teacher_classes.html",
        teacher_name=session["teacher_name"],
        schedules=schedules,
        assigned_courses=assigned_courses,
        today=today
    )


# =========================================================
# TEACHER LOGOUT
# =========================================================

@app.route("/teacher/logout")
def teacher_logout():

    session.pop("teacher_id", None)
    session.pop("teacher_name", None)
    session.pop("teacher_login", None)

    return redirect(
        url_for("teacher_login")
    )


# =========================================================
# START ATTENDANCE SESSION
# =========================================================

@app.route(
    "/teacher/attendance/<int:schedule_id>",
    methods=["GET", "POST"]
)
def start_attendance(schedule_id):

    if "teacher_id" not in session:
        return redirect(url_for("teacher_login"))

    teacher_id = session["teacher_id"]

    conn = database.get_db()

    schedule = conn.execute(
        """
        SELECT

            class_schedule.*,

            courses.course_code,
            courses.course_name,
            courses.year,
            courses.semester,
            courses.branch

        FROM class_schedule

        JOIN courses
            ON courses.id =
               class_schedule.course_id

        WHERE class_schedule.id = ?
        AND class_schedule.teacher_id = ?
        """,
        (
            schedule_id,
            teacher_id
        )
    ).fetchone()

    conn.close()

    if not schedule:

        return (
            "Class not found or you are not authorized "
            "to access it.",
            404
        )

    # Current date/time
    now = datetime.now()

    today = now.strftime("%A")
    current_time = now.time()

    # =====================================================
    # CONVERT TIMES
    # =====================================================

    start_time = datetime.strptime(
        schedule["start_time"],
        "%H:%M"
    ).time()

    end_time = datetime.strptime(
        schedule["end_time"],
        "%H:%M"
    ).time()

    # =====================================================
    # ATTENDANCE WINDOW
    # =====================================================

    end_datetime = datetime.combine(
        now.date(),
        end_time
    )

    attendance_start_datetime = (
        end_datetime
        - timedelta(
            minutes=int(
                schedule["attendance_window"]
            )
        )
    )

    attendance_start = (
        attendance_start_datetime.time()
    )

    # =====================================================
    # CHECK ATTENDANCE WINDOW & PREPARE STATUS
    # =====================================================

    is_today = (schedule["day"].strip().lower() == today.lower())
    in_window = is_today and (attendance_start <= current_time <= end_time)

    window_status_message = ""
    if not is_today:
        window_status_message = f"This class is scheduled for {schedule['day']}. Manual instructor override is active."
    elif current_time < attendance_start:
        remaining_seconds = int((attendance_start_datetime - now).total_seconds())
        minutes = max(0, remaining_seconds // 60)
        window_status_message = f"Automated window opens in approx {minutes} min ({attendance_start_datetime.strftime('%I:%M %p')}). Manual instructor override is active."
    elif current_time > end_time:
        window_status_message = f"Automated window closed at {end_datetime.strftime('%I:%M %p')}. Manual instructor override is active."

    # =====================================================
    # CREATE ATTENDANCE SESSION
    # =====================================================

    if request.method == "POST":

        topic = request.form["topic"].strip()

        if not topic:

            return render_template(
                "attendance_session.html",
                schedule=schedule,
                allowed=True,
                in_window=in_window,
                window_status_message=window_status_message,
                error="Please enter today's topic.",
                current_time=now.strftime("%I:%M %p"),
                attendance_start=(
                    attendance_start_datetime
                    .strftime("%I:%M %p")
                ),
                attendance_end=(
                    end_datetime
                    .strftime("%I:%M %p")
                )
            )

        conn = database.get_db()

        today_date = now.strftime(
            "%Y-%m-%d"
        )

        # Check existing session
        existing_session = conn.execute(
            """
            SELECT *
            FROM attendance_sessions
            WHERE schedule_id = ?
            AND date = ?
            """,
            (
                schedule_id,
                today_date
            )
        ).fetchone()

        if existing_session:

            session_id = existing_session["id"]

            # Update topic if needed
            conn.execute(
                """
                UPDATE attendance_sessions
                SET topic = ?
                WHERE id = ?
                """,
                (
                    topic,
                    session_id
                )
            )

            conn.commit()

        else:

            cursor = conn.execute(
                """
                INSERT INTO attendance_sessions
                (
                    schedule_id,
                    date,
                    topic
                )
                VALUES (?, ?, ?)
                """,
                (
                    schedule_id,
                    today_date,
                    topic
                )
            )

            conn.commit()

            session_id = cursor.lastrowid

        conn.close()

        return redirect(
            url_for(
                "mark_attendance",
                session_id=session_id
            )
        )

    # =====================================================
    # SHOW ATTENDANCE SESSION PAGE
    # =====================================================

    return render_template(
        "attendance_session.html",
        schedule=schedule,
        allowed=True,
        in_window=in_window,
        window_status_message=window_status_message,
        current_time=now.strftime("%I:%M %p"),
        attendance_start=(
            attendance_start_datetime
            .strftime("%I:%M %p")
        ),
        attendance_end=(
            end_datetime
            .strftime("%I:%M %p")
        )
    )


# =========================================================
# FACE ATTENDANCE
# =========================================================

@app.route(
    "/teacher/attendance/session/<int:session_id>"
)
def mark_attendance(session_id):

    if "teacher_id" not in session:
        return redirect(url_for("teacher_login"))

    conn = database.get_db()

    attendance_session = conn.execute(
        """
        SELECT

            attendance_sessions.*,

            class_schedule.teacher_id,
            class_schedule.start_time,
            class_schedule.end_time,
            class_schedule.attendance_window,

            courses.course_code,
            courses.course_name

        FROM attendance_sessions

        JOIN class_schedule
            ON class_schedule.id =
               attendance_sessions.schedule_id

        JOIN courses
            ON courses.id =
               class_schedule.course_id

        WHERE attendance_sessions.id = ?

        AND class_schedule.teacher_id = ?
        """,
        (
            session_id,
            session["teacher_id"]
        )
    ).fetchone()

    if not attendance_session:

        conn.close()

        return (
            "Attendance session not found.",
            404
        )

    marked_records = conn.execute(
        """
        SELECT
            attendance.id,
            attendance.status,
            attendance.marked_at,
            students.student_id,
            students.name AS student_name
        FROM attendance
        JOIN students ON students.id = attendance.student_id
        WHERE attendance.session_id = ?
        ORDER BY attendance.marked_at DESC
        """,
        (session_id,)
    ).fetchall()

    conn.close()

    return render_template(
        "mark_attendance.html",
        attendance_session=attendance_session,
        marked_records=marked_records
    )

# =========================================================
# LIVE FACE RECOGNITION API
# =========================================================

@app.route(
    "/teacher/attendance/session/<int:session_id>/recognize",
    methods=["POST"]
)
def recognize_attendance(session_id):

    # -----------------------------------------------------
    # TEACHER LOGIN
    # -----------------------------------------------------

    if "teacher_id" not in session:

        return {
            "success": False,
            "message": "Teacher login required."
        }, 401


    # -----------------------------------------------------
    # GET IMAGE
    # -----------------------------------------------------

    image = request.files.get("image")

    if not image:

        return {
            "success": False,
            "message": "No camera image received."
        }, 400


    # -----------------------------------------------------
    # GET ATTENDANCE SESSION
    # -----------------------------------------------------

    conn = database.get_db()

    attendance_session = conn.execute(
        """
        SELECT

            attendance_sessions.*,

            class_schedule.teacher_id,
            class_schedule.course_id,
            class_schedule.start_time,
            class_schedule.end_time,
            class_schedule.attendance_window,

            courses.course_code,
            courses.course_name,
            courses.year,
            courses.semester,
            courses.branch

        FROM attendance_sessions

        JOIN class_schedule
            ON class_schedule.id =
               attendance_sessions.schedule_id

        JOIN courses
            ON courses.id =
               class_schedule.course_id

        WHERE attendance_sessions.id = ?

        AND class_schedule.teacher_id = ?
        """,
        (
            session_id,
            session["teacher_id"]
        )
    ).fetchone()

    if not attendance_session:

        conn.close()

        return {
            "success": False,
            "message": "Attendance session not found."
        }, 404


    # -----------------------------------------------------
    # CHECK ATTENDANCE TIME
    # -----------------------------------------------------

    now = datetime.now()
    today_date = now.strftime("%Y-%m-%d")

    # Ensure this session is active for today
    if attendance_session["date"] != today_date:

        conn.close()

        return {
            "success": False,
            "message": "This attendance session is from a previous date."
        }, 403


    # -----------------------------------------------------
    # RECOGNIZE FACE
    # -----------------------------------------------------

    try:

        result = recognize_face(
            image.read(),
            threshold=0.45
        )

    except Exception as e:

        conn.close()

        print(
            "Recognition error:",
            e
        )

        return {
            "success": False,
            "message": "Face recognition failed."
        }, 500


    # -----------------------------------------------------
    # UNKNOWN FACE OR NO FACE DETECTED
    # -----------------------------------------------------

    if not result["recognized"]:

        conn.close()

        face_detected = result.get("face_detected", False)

        return {
            "success": True,
            "recognized": False,
            "face_detected": face_detected,
            "message": "Unknown face." if face_detected else "No face detected.",
            "confidence": result[
                "confidence"
            ]
        }


    student_code = str(
        result["student_id"]
    )


    # -----------------------------------------------------
    # FIND STUDENT
    # -----------------------------------------------------

    student = conn.execute(
        """
        SELECT *
        FROM students

        WHERE student_id = ?
        """,
        (student_code,)
    ).fetchone()


    if not student:

        conn.close()

        return {
            "success": True,
            "recognized": False,
            "face_detected": True,
            "message": "Student not found in registry."
        }


    # -----------------------------------------------------
    # CHECK STUDENT ACADEMIC MATCH
    # -----------------------------------------------------

    if (
        str(student["year"]).strip().lower()
        != str(attendance_session["year"]).strip().lower()
        or
        str(student["semester"]).strip().lower()
        != str(attendance_session["semester"]).strip().lower()
        or
        str(student["branch"]).strip().lower()
        != str(attendance_session["branch"]).strip().lower()
    ):

        conn.close()

        return {
            "success": True,
            "recognized": True,
            "allowed": False,
            "student_name": student["name"],
            "student_id": student["student_id"],
            "message": (
                "Student is not assigned "
                "to this class."
            )
        }


    # -----------------------------------------------------
    # CHECK DUPLICATE ATTENDANCE
    # -----------------------------------------------------

    existing = conn.execute(
        """
        SELECT *
        FROM attendance

        WHERE session_id = ?
        AND student_id = ?
        """,
        (
            session_id,
            student["id"]
        )
    ).fetchone()


    if existing:

        conn.close()

        return {
            "success": True,
            "recognized": True,
            "already_marked": True,
            "student_name": student["name"],
            "student_id": student["student_id"],
            "confidence": result[
                "confidence"
            ],
            "message": "Attendance already marked."
        }


    # -----------------------------------------------------
    # MARK PRESENT
    # -----------------------------------------------------

    conn.execute(
        """
        INSERT INTO attendance
        (
            session_id,
            student_id,
            status,
            marked_at
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            session_id,
            student["id"],
            "Present",
            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        )
    )

    conn.commit()

    conn.close()


    # -----------------------------------------------------
    # SUCCESS
    # -----------------------------------------------------

    return {
        "success": True,
        "recognized": True,
        "already_marked": False,
        "student_name": student["name"],
        "student_id": student["student_id"],
        "confidence": result[
            "confidence"
        ],
        "message": "Attendance marked Present."
    }

# =========================================================
# STUDENT FACE REGISTRATION
# =========================================================

@app.route("/admin/students/<int:student_id>/face", methods=["GET", "POST"])
def register_face(student_id):

    if "admin" not in session:
        if request.method == "POST":
            return {
                "success": False,
                "message": "Admin session expired. Please log in again."
            }, 401
        return redirect(url_for("admin_login"))

    # -----------------------------------------------------
    # GET STUDENT
    # -----------------------------------------------------

    conn = database.get_db()

    student = conn.execute(
        """
        SELECT *
        FROM students
        WHERE id = ?
        """,
        (student_id,)
    ).fetchone()

    conn.close()

    if not student:
        if request.method == "POST":
            return {
                "success": False,
                "message": "Student not found."
            }, 404
        return "Student not found", 404

    # -----------------------------------------------------
    # SHOW PAGE
    # -----------------------------------------------------

    if request.method == "GET":

        return render_template(
            "face_register.html",
            student=student
        )

    # -----------------------------------------------------
    # POST - RECEIVE IMAGE
    # -----------------------------------------------------

    print("\n========== FACE UPLOAD ==========")
    print("Student:", student["student_id"])
    print("Files received:", list(request.files.keys()))

    image = request.files.get("image")

    # Extra fallback
    if image is None:
        image = request.files.get("photo")

    if image is None:
        image = request.files.get("file")

    if image is None:
        print("ERROR: No image received!")
        print("Form data:", list(request.form.keys()))
        print("================================\n")

        return {
            "success": False,
            "message": "No image received by Flask."
        }, 400

    if image.filename == "":
        return {
            "success": False,
            "message": "Empty image received."
        }, 400

    # -----------------------------------------------------
    # DATASET FOLDER
    # -----------------------------------------------------

    student_code = str(student["student_id"])

    student_folder = os.path.join(
        "dataset",
        student_code
    )

    os.makedirs(
        student_folder,
        exist_ok=True
    )

    # -----------------------------------------------------
    # RESET / FIRST IMAGE CHECK (FOR RECAPTURE)
    # -----------------------------------------------------

    if (
        request.form.get("is_first") == "1"
        or request.form.get("reset") == "1"
    ):
        for file in os.listdir(student_folder):
            if file.lower().endswith(
                (".jpg", ".jpeg", ".png")
            ):
                try:
                    os.remove(
                        os.path.join(
                            student_folder,
                            file
                        )
                    )
                except Exception:
                    pass

    # -----------------------------------------------------
    # COUNT EXISTING IMAGES
    # -----------------------------------------------------

    existing_images = sorted([
        file
        for file in os.listdir(student_folder)
        if file.lower().endswith(
            (".jpg", ".jpeg", ".png")
        )
    ])

    image_count = len(existing_images)

    print("Existing images:", image_count)

    # -----------------------------------------------------
    # MAX 5
    # -----------------------------------------------------

    if image_count >= 5:

        return {
            "success": False,
            "message": "All 5 images are already captured.",
            "count": 5,
            "complete": True
        }, 400

    # -----------------------------------------------------
    # SAVE IMAGE
    # -----------------------------------------------------

    image_number = image_count + 1

    filename = f"{image_number}.jpg"

    filepath = os.path.join(
        student_folder,
        filename
    )

    try:

        image.save(filepath)

        print(
            f"Saved image: {filepath}"
        )

    except Exception as e:

        print(
            f"ERROR saving image: {e}"
        )

        return {
            "success": False,
            "message": f"Error saving image: {e}"
        }, 500

    # -----------------------------------------------------
    # VALIDATE FACE & PRE-CACHE EMBEDDING
    # -----------------------------------------------------

    face_detected, _ = save_incremental_embedding(
        student_code,
        image_number,
        filepath
    )

    if not face_detected:
        try:
            os.remove(filepath)
        except Exception:
            pass

        return {
            "success": False,
            "message": "No face detected in this photo. Please position your face inside the frame and retry.",
            "count": image_count,
            "complete": False
        }, 400

    # -----------------------------------------------------
    # AFTER 5TH IMAGE
    # -----------------------------------------------------

    if image_number == 5:

        print("\n====================================")
        print(
            f"Generating embedding for {student_code}"
        )
        print("====================================")

        try:

            embedding_generated = (
                generate_student_embedding(
                    student_code
                )
            )

        except Exception as e:

            print(
                f"Embedding error: {e}"
            )

            return {
                "success": False,
                "count": 5,
                "message": (
                    "5 images saved, but embedding "
                    f"generation failed: {e}"
                ),
                "complete": False
            }, 500

        # -------------------------------------------------
        # EMBEDDING SUCCESS
        # -------------------------------------------------

        if embedding_generated:

            conn = database.get_db()

            conn.execute(
                """
                UPDATE students
                SET face_registered = 1
                WHERE id = ?
                """,
                (student_id,)
            )

            conn.commit()
            conn.close()

            print(
                f"Face registration completed for "
                f"{student_code}"
            )

            print("====================================\n")

            return {
                "success": True,
                "count": 5,
                "message": (
                    "Face registration completed successfully!"
                ),
                "embedding_generated": True,
                "complete": True
            }

        # -------------------------------------------------
        # EMBEDDING FAILED
        # -------------------------------------------------

        return {
            "success": False,
            "count": 5,
            "message": (
                "Images saved, but face embedding "
                "generation failed."
            ),
            "embedding_generated": False,
            "complete": False
        }, 500

    # -----------------------------------------------------
    # IMAGE SAVED
    # -----------------------------------------------------

    return {
        "success": True,
        "count": image_number,
        "message": (
            f"Image {image_number}/5 captured successfully."
        ),
        "embedding_generated": False,
        "complete": False
    }

# =========================================================
# ADMIN ATTENDANCE HISTORY
# =========================================================

@app.route("/admin/attendance")
def attendance_history():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = database.get_db()

    attendance_records = conn.execute(
        """
        SELECT
            attendance.id,
            attendance.status,
            attendance.marked_at,

            students.student_id,
            students.name AS student_name,

            attendance_sessions.date,
            attendance_sessions.topic,

            courses.course_code,
            courses.course_name

        FROM attendance

        JOIN students
            ON students.id = attendance.student_id

        JOIN attendance_sessions
            ON attendance_sessions.id = attendance.session_id

        JOIN class_schedule
            ON class_schedule.id =
               attendance_sessions.schedule_id

        JOIN courses
            ON courses.id =
               class_schedule.course_id

        ORDER BY
            attendance.marked_at DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "attendance.html",
        attendance_records=attendance_records
    )

# =========================================================
# STUDENT LOGIN
# =========================================================

@app.route("/student/login", methods=["GET", "POST"])
def student_login():

    if "student_id" in session:
        return redirect(url_for("student_dashboard"))

    if request.method == "POST":

        student_id = request.form.get("student_id", "").strip()
        password = request.form.get("password", "").strip()

        conn = database.get_db()

        student = conn.execute(
            """
            SELECT *
            FROM students
            WHERE student_id = ?
            """,
            (student_id,)
        ).fetchone()

        conn.close()

        if not student:
            return render_template(
                "student_login.html",
                error="Invalid Student ID / Roll Number."
            )

        # Authenticate: If a password was set in DB, verify it.
        # Otherwise, accept Student ID as default password or blank.
        stored_password = student["password"] if "password" in student.keys() else None

        valid_auth = False
        if stored_password:
            valid_auth = (password == stored_password)
        else:
            valid_auth = (password == student["student_id"] or password == "")

        if valid_auth:
            session["student_id"] = student["student_id"]
            session["student_db_id"] = student["id"]
            session["student_name"] = student["name"]
            return redirect(url_for("student_dashboard"))
        else:
            return render_template(
                "student_login.html",
                error="Invalid password. Default password is your Student ID / Roll Number."
            )

    return render_template("student_login.html")


# =========================================================
# STUDENT LOGOUT
# =========================================================

@app.route("/student/logout")
def student_logout():

    session.pop("student_id", None)
    session.pop("student_db_id", None)
    session.pop("student_name", None)

    return redirect(url_for("student_login"))


# =========================================================
# STUDENT DASHBOARD
# =========================================================

@app.route("/student/dashboard")
def student_dashboard():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    conn = database.get_db()

    student = conn.execute(
        """
        SELECT *
        FROM students
        WHERE student_id = ?
        """,
        (session["student_id"],)
    ).fetchone()

    if not student:
        session.clear()
        conn.close()
        return redirect(url_for("student_login"))

    # Courses matching student's year, semester, branch
    courses = conn.execute(
        """
        SELECT *
        FROM courses
        WHERE year = ? AND semester = ? AND branch = ?
        ORDER BY course_code
        """,
        (student["year"], student["semester"], student["branch"])
    ).fetchall()

    # All attendance sessions conducted for student's courses or where student was recorded
    records = conn.execute(
        """
        SELECT 
            attendance_sessions.id AS session_id,
            attendance_sessions.date,
            attendance_sessions.topic,
            courses.id AS course_id,
            courses.course_code,
            courses.course_name,
            teachers.name AS teacher_name,
            class_schedule.day,
            class_schedule.start_time,
            class_schedule.end_time,
            CASE WHEN att.id IS NOT NULL THEN 'Present' ELSE 'Absent' END AS status,
            att.marked_at
        FROM attendance_sessions
        JOIN class_schedule ON class_schedule.id = attendance_sessions.schedule_id
        JOIN courses ON courses.id = class_schedule.course_id
        LEFT JOIN teachers ON teachers.id = class_schedule.teacher_id
        LEFT JOIN attendance att ON att.session_id = attendance_sessions.id AND att.student_id = ?
        WHERE (courses.year = ? AND courses.semester = ? AND courses.branch = ?)
           OR att.id IS NOT NULL
        ORDER BY attendance_sessions.date DESC, attendance_sessions.id DESC
        """,
        (student["id"], student["year"], student["semester"], student["branch"])
    ).fetchall()

    total_conducted = len(records)
    total_present = sum(1 for r in records if r["status"] == "Present")
    total_absent = total_conducted - total_present
    overall_pct = (total_present / total_conducted * 100.0) if total_conducted > 0 else 100.0

    # Subject-wise stats
    course_map = {}
    for c in courses:
        course_map[c["id"]] = {
            "course_id": c["id"],
            "course_code": c["course_code"],
            "course_name": c["course_name"],
            "total": 0,
            "present": 0,
            "absent": 0,
            "pct": 100.0
        }

    for r in records:
        cid = r["course_id"]
        if cid not in course_map:
            course_map[cid] = {
                "course_id": cid,
                "course_code": r["course_code"],
                "course_name": r["course_name"],
                "total": 0,
                "present": 0,
                "absent": 0,
                "pct": 100.0
            }
        course_map[cid]["total"] += 1
        if r["status"] == "Present":
            course_map[cid]["present"] += 1
        else:
            course_map[cid]["absent"] += 1

    for item in course_map.values():
        if item["total"] > 0:
            item["pct"] = round((item["present"] / item["total"]) * 100.0, 1)
        else:
            item["pct"] = 100.0

    courses_stats = list(course_map.values())

    # Today's classes
    today_name = datetime.now().strftime("%A")
    today_classes = conn.execute(
        """
        SELECT 
            class_schedule.id AS schedule_id,
            class_schedule.day,
            class_schedule.start_time,
            class_schedule.end_time,
            courses.course_code,
            courses.course_name,
            teachers.name AS teacher_name
        FROM class_schedule
        JOIN courses ON courses.id = class_schedule.course_id
        LEFT JOIN teachers ON teachers.id = class_schedule.teacher_id
        WHERE courses.year = ? AND courses.semester = ? AND courses.branch = ?
          AND class_schedule.day = ?
        ORDER BY class_schedule.start_time
        """,
        (student["year"], student["semester"], student["branch"], today_name)
    ).fetchall()

    conn.close()

    recent_records = records[:10]

    return render_template(
        "student_dashboard.html",
        student=student,
        total_conducted=total_conducted,
        total_present=total_present,
        total_absent=total_absent,
        overall_pct=overall_pct,
        courses_stats=courses_stats,
        today_name=today_name,
        today_classes=today_classes,
        recent_records=recent_records
    )


# =========================================================
# STUDENT ATTENDANCE HISTORY
# =========================================================

@app.route("/student/attendance")
def student_attendance():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    conn = database.get_db()

    student = conn.execute(
        """
        SELECT *
        FROM students
        WHERE student_id = ?
        """,
        (session["student_id"],)
    ).fetchone()

    if not student:
        session.clear()
        conn.close()
        return redirect(url_for("student_login"))

    courses = conn.execute(
        """
        SELECT *
        FROM courses
        WHERE year = ? AND semester = ? AND branch = ?
        ORDER BY course_code
        """,
        (student["year"], student["semester"], student["branch"])
    ).fetchall()

    all_records = conn.execute(
        """
        SELECT 
            attendance_sessions.id AS session_id,
            attendance_sessions.date,
            attendance_sessions.topic,
            courses.id AS course_id,
            courses.course_code,
            courses.course_name,
            teachers.name AS teacher_name,
            class_schedule.day,
            class_schedule.start_time,
            class_schedule.end_time,
            CASE WHEN att.id IS NOT NULL THEN 'Present' ELSE 'Absent' END AS status,
            att.marked_at
        FROM attendance_sessions
        JOIN class_schedule ON class_schedule.id = attendance_sessions.schedule_id
        JOIN courses ON courses.id = class_schedule.course_id
        LEFT JOIN teachers ON teachers.id = class_schedule.teacher_id
        LEFT JOIN attendance att ON att.session_id = attendance_sessions.id AND att.student_id = ?
        WHERE (courses.year = ? AND courses.semester = ? AND courses.branch = ?)
           OR att.id IS NOT NULL
        ORDER BY attendance_sessions.date DESC, attendance_sessions.id DESC
        """,
        (student["id"], student["year"], student["semester"], student["branch"])
    ).fetchall()

    conn.close()

    course_filter = request.args.get("course_id", "").strip()
    status_filter = request.args.get("status", "").strip()

    filtered = []
    for r in all_records:
        if course_filter and str(r["course_id"]) != course_filter:
            continue
        if status_filter and r["status"] != status_filter:
            continue
        filtered.append(r)

    present_count = sum(1 for r in filtered if r["status"] == "Present")
    absent_count = len(filtered) - present_count
    filtered_pct = (present_count / len(filtered) * 100.0) if len(filtered) > 0 else 100.0

    return render_template(
        "student_attendance.html",
        student=student,
        courses=courses,
        records=filtered,
        selected_course=course_filter,
        selected_status=status_filter,
        present_count=present_count,
        absent_count=absent_count,
        filtered_pct=filtered_pct
    )


# =========================================================
# STUDENT SCHEDULE (TIMETABLE)
# =========================================================

@app.route("/student/schedule")
def student_schedule():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    conn = database.get_db()

    student = conn.execute(
        """
        SELECT *
        FROM students
        WHERE student_id = ?
        """,
        (session["student_id"],)
    ).fetchone()

    if not student:
        session.clear()
        conn.close()
        return redirect(url_for("student_login"))

    schedule_rows = conn.execute(
        """
        SELECT 
            class_schedule.id AS schedule_id,
            class_schedule.day,
            class_schedule.start_time,
            class_schedule.end_time,
            courses.course_code,
            courses.course_name,
            teachers.name AS teacher_name
        FROM class_schedule
        JOIN courses ON courses.id = class_schedule.course_id
        LEFT JOIN teachers ON teachers.id = class_schedule.teacher_id
        WHERE courses.year = ? AND courses.semester = ? AND courses.branch = ?
        ORDER BY class_schedule.start_time
        """,
        (student["year"], student["semester"], student["branch"])
    ).fetchall()

    conn.close()

    week_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    schedule_by_day = {day: [] for day in week_days}
    for row in schedule_rows:
        day = row["day"]
        if day in schedule_by_day:
            schedule_by_day[day].append(row)
        else:
            schedule_by_day[day] = [row]

    today_name = datetime.now().strftime("%A")

    return render_template(
        "student_schedule.html",
        student=student,
        week_days=week_days,
        schedule_by_day=schedule_by_day,
        today_name=today_name
    )


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )