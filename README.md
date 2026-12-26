# 🎓 Smart Attendance System

A **web-based smart attendance management system** that uses **face recognition** to automatically mark student attendance.

The system provides separate panels for **Admin, Teacher, and Student** and stores attendance records in a local **SQLite database**.

---

## 📌 Project Overview

Traditional attendance systems usually require teachers to manually call names or students to sign attendance sheets.

This project automates the process using:

* 👤 Student face registration
* 📷 Webcam-based face recognition
* 🤖 AI-powered face embeddings
* 🧑‍🏫 Teacher attendance sessions
* ⏰ Attendance time restrictions
* 🗄️ SQLite database
* 🌐 Flask web application
* 📊 Attendance history

The teacher starts an attendance session and the system uses the webcam to recognize registered students.

When a student's face is recognized, the system automatically records the student as **Present**.

---

# ✨ Features

## 👨‍💼 Admin

The Admin controls the complete system.

### Student Management

* Add students
* View students
* Store:

  * Student ID
  * Name
  * Year
  * Semester
  * Branch
  * Division
* Register student's face

### Teacher Management

* Add teachers
* View teachers
* Assign teacher login credentials

### Course Management

* Create courses
* Store:

  * Course code
  * Course name
  * Year
  * Semester
  * Branch

### Teacher Assignment

* Assign courses to teachers

### Timetable Management

Admin can create class schedules using:

* Course
* Teacher
* Day
* Start time
* End time
* Attendance window

### Attendance History

Admin can view recorded attendance including:

* Date
* Student ID
* Student name
* Course
* Topic
* Attendance status
* Attendance time

---

# 👨‍🏫 Teacher

Teachers have their own login.

After logging in, the teacher can:

* View assigned classes
* View today's timetable
* Start an attendance session
* Enter the class topic
* Use the webcam for face recognition
* Automatically mark recognized students Present
* Prevent duplicate attendance
* Stop the attendance session

---

# 👨‍🎓 Student

The student side is intended to allow students to:

* Login
* View their attendance
* Check subject-wise attendance
* View attendance history
* Check attendance percentage

> The current core implementation focuses primarily on Admin and Teacher attendance processing. Student attendance reporting can be extended from the existing attendance database.

---

# 🤖 Face Recognition

The project uses **InsightFace** and **ONNX Runtime** for face detection and recognition.

InsightFace's Python package provides face analysis functionality through ONNX Runtime.

The project uses the `buffalo_l` model through:

```python
FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)
```

---

# 🔄 How Face Recognition Works

The process is simple:

```text
Student Registration
        ↓
Capture 5 Face Images
        ↓
Detect Face
        ↓
Generate Face Embeddings
        ↓
Save Embedding
        ↓
Teacher Starts Attendance
        ↓
Webcam Captures Face
        ↓
Generate New Embedding
        ↓
Compare With Registered Embeddings
        ↓
Student Recognized
        ↓
Attendance Marked Present
```

---

# 🧠 What is a Face Embedding?

A face embedding is a numerical representation of a person's face.

Instead of storing only the image, the system converts the detected face into a numerical vector.

For example:

```text
Face Image
     ↓
Face Detection
     ↓
Face Recognition Model
     ↓
Numerical Embedding
     ↓
Comparison
```

During attendance, the new face embedding is compared with the registered student embeddings.

The system selects the closest matching registered student when the similarity passes the configured threshold.

---

# 📸 Student Face Registration

During registration:

1. Admin selects a student.
2. Camera starts.
3. Student looks at the camera.
4. The system captures **5 images**.
5. Each image is processed.
6. Face embeddings are generated.
7. The embeddings are combined.
8. The final embedding is saved.

The generated embedding is stored in:

```text
encodings/
```

Example:

```text
encodings/
├── 303.npy
├── 304.npy
└── 305.npy
```

---

# 📷 Live Attendance

When a teacher starts attendance:

```text
Teacher Login
      ↓
Today's Class
      ↓
Start Attendance
      ↓
Enter Topic
      ↓
Camera Starts
      ↓
Face Recognition
      ↓
Student Identified
      ↓
Attendance Saved
```

The live attendance screen displays:

* Student name
* Student ID
* Recognition confidence
* Attendance status
* Students already marked present

---

# ⏰ Attendance Time Restriction

Attendance is not available at any random time.

The system checks the class schedule and attendance window.

For example:

```text
Class:
10:00 AM - 11:00 AM

Attendance Window:
Last 10 minutes

Attendance allowed:
10:50 AM - 11:00 AM
```

After the class ends, the attendance session is closed.

This prevents attendance from being marked outside the configured class period.

---

# 🚫 Duplicate Attendance Protection

A student cannot be marked Present multiple times for the same attendance session.

The database contains a unique relationship between:

```text
Session + Student
```

Therefore:

```text
First recognition
       ↓
Present ✓

Second recognition
       ↓
Already marked
       ↓
No duplicate record
```

---

# 🗄️ Database

The project uses **SQLite**.

Database location:

```text
database/attendance.db
```

The database contains the following main tables:

```text
admins
teachers
students
courses
teacher_assignments
class_schedule
attendance_sessions
attendance
```

---

# 📊 Database Structure

## admins

Stores administrator login information.

```text
id
username
password
```

---

## students

Stores student information.

```text
id
student_id
name
year
semester
branch
division
face_registered
created_at
```

---

## teachers

Stores teacher information.

```text
id
teacher_id
name
username
password
created_at
```

---

## courses

Stores course information.

```text
id
course_code
course_name
year
semester
branch
```

---

## teacher_assignments

Connects teachers with courses.

```text
id
teacher_id
course_id
```

---

## class_schedule

Stores the timetable.

```text
id
course_id
teacher_id
day
start_time
end_time
attendance_window
```

---

## attendance_sessions

Stores an attendance session for a particular class.

```text
id
schedule_id
date
topic
created_at
```

---

## attendance

Stores individual attendance records.

```text
id
session_id
student_id
status
marked_at
```

---

# 🏗️ Project Architecture

The application follows a simple Flask architecture:

```text
                    ┌─────────────────┐
                    │   Web Browser   │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │      Flask      │
                    │    app.py       │
                    └───────┬─────────┘
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
       ┌────────────┐ ┌────────────┐ ┌────────────┐
       │  Database  │ │Face Engine │ │  Templates │
       │  SQLite    │ │ InsightFace│ │HTML/CSS/JS │
       └────────────┘ └────────────┘ └────────────┘
```

---

# 📁 Project Structure

```text
SmartAttendance/
│
├── venv/
│
├── app.py
├── database.py
├── face_engine.py
├── requirements.txt
│
├── database/
│   └── attendance.db
│
├── dataset/
│   ├── 303/
│   │   ├── 1.jpg
│   │   ├── 2.jpg
│   │   ├── 3.jpg
│   │   ├── 4.jpg
│   │   └── 5.jpg
│   │
│   └── ...
│
├── encodings/
│   ├── 303.npy
│   └── ...
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── admin_dashboard.html
│   ├── students.html
│   ├── add_student.html
│   ├── teachers.html
│   ├── add_teacher.html
│   ├── courses.html
│   ├── schedule.html
│   ├── teacher_login.html
│   ├── teacher_dashboard.html
│   ├── attendance_session.html
│   ├── mark_attendance.html
│   ├── face_register.html
│   └── attendance.html
│
└── static/
    ├── css/
    │   └── style.css
    │
    └── js/
```

---

# 🛠️ Technologies Used

| Technology   | Purpose                        |
| ------------ | ------------------------------ |
| Python       | Main programming language      |
| Flask        | Backend web framework          |
| HTML         | Web page structure             |
| CSS          | User interface styling         |
| JavaScript   | Browser interaction and webcam |
| SQLite       | Database                       |
| OpenCV       | Image processing               |
| InsightFace  | Face recognition               |
| ONNX Runtime | AI model execution             |
| NumPy        | Numerical operations           |
| Pandas       | Data handling                  |
| Git/GitHub   | Version control                |

InsightFace currently requires Python 3.10+ for its Python package, so the project's Python 3.14 environment satisfies that requirement.

---

# 💻 Requirements

Before running the project, install:

* Python 3.10 or newer
* VS Code
* Webcam
* Git (optional)
* Internet connection for initial package/model setup

Recommended:

```text
Python 3.14
Windows 10/11
4 GB+ RAM
Working webcam
```

---

# 🚀 Installation

## Step 1 — Clone the Repository

```bash
git clone <YOUR-GITHUB-REPOSITORY-URL>
```

Go inside the project:

```bash
cd SmartAttendance
```

---

# Step 2 — Create Virtual Environment

```bash
python -m venv venv
```

---

# Step 3 — Activate Virtual Environment

### Windows PowerShell

```powershell
venv\Scripts\Activate.ps1
```

If activated correctly, you should see:

```text
(venv)
```

at the beginning of your terminal.

Example:

```text
(venv) PS C:\Users\HP\SmartAttendance>
```

---

# Step 4 — Install Dependencies

Run:

```bash
python -m pip install -r requirements.txt
```

If `requirements.txt` does not exist or needs updating, install the main packages:

```bash
pip install flask
pip install opencv-python
pip install numpy
pip install pandas
pip install insightface
pip install onnxruntime
```

InsightFace's current Python package installs ONNX Runtime as its base inference backend.

---

# Step 5 — Run the Application

Start Flask:

```bash
python app.py
```

You should see something similar to:

```text
Running on http://127.0.0.1:5000
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

---

# 🔐 Default Admin Login

The project creates a default administrator account.

```text
Username:
admin

Password:
admin123
```

> For a real deployment, change the default password and use proper password hashing.

---

# 👨‍💼 Admin Workflow

After Admin login:

```text
Admin Dashboard
       │
       ├── Students
       │      └── Add Student
       │             └── Register Face
       │
       ├── Teachers
       │      └── Add Teacher
       │
       ├── Courses
       │      └── Add Course
       │
       ├── Timetable
       │      └── Create Class
       │
       └── Attendance
              └── View Attendance History
```

---

# 👨‍🏫 Teacher Workflow

```text
Teacher Login
      ↓
Teacher Dashboard
      ↓
Today's Classes
      ↓
Select Class
      ↓
Start Attendance
      ↓
Enter Topic
      ↓
Start Camera
      ↓
Face Recognition
      ↓
Student Present
      ↓
Attendance Saved
```

---

# 👨‍🎓 Student Workflow

The intended student workflow is:

```text
Student Login
      ↓
Student Dashboard
      ↓
My Attendance
      ↓
Select Subject
      ↓
View Attendance
      ↓
View Percentage
```

---

# 🧪 Testing the Face Recognition

For the best result during registration:

### Student should:

* Face the camera directly
* Keep enough light on the face
* Avoid covering the face
* Keep the face inside the camera frame
* Capture clear images

Five images are collected during registration.

During attendance, the student should look toward the webcam.

---

# 📈 Recognition Process

The recognition system calculates similarity between:

```text
Live Face Embedding
        │
        ▼
Compare with
Registered Embeddings
        │
        ▼
Find Highest Similarity
        │
        ▼
Check Threshold
        │
        ▼
Recognized / Not Recognized
```

The current implementation uses:

```python
threshold=0.45
```

The similarity is calculated using the normalized embeddings.

---

# 🔒 Data Storage

The project stores data locally.

### Student images

```text
dataset/
```

### Face embeddings

```text
encodings/
```

### Attendance database

```text
database/attendance.db
```

No external attendance server is required for the local version.

---

# ⚠️ Important Notes

## Webcam

The browser needs permission to access the webcam.

If the camera does not work:

1. Check whether another application is using the camera.
2. Check Windows camera permissions.
3. Try another browser.
4. Make sure the laptop has a working webcam.

---

## InsightFace Model

On first use, InsightFace may download the required model package. The official documentation states that `FaceAnalysis()` can download the model package automatically when needed.

Therefore, the first startup may take longer.

Later startups should normally be faster because the model is already available locally.

---

# 🐛 Common Problems

## Problem 1 — Flask command not found

Use:

```bash
python app.py
```

instead of:

```bash
flask run
```

---

## Problem 2 — Virtual environment not activated

Run:

```powershell
venv\Scripts\Activate.ps1
```

Then check:

```bash
python --version
```

---

## Problem 3 — Camera not found

Check:

* Camera connection
* Windows camera permissions
* Browser camera permission
* Whether another application is using the webcam

---

## Problem 4 — Face not recognized

Try:

* Better lighting
* Face camera directly
* Move closer to camera
* Register the face again
* Make sure the student has a `.npy` file in `encodings/`

Example:

```text
encodings/
└── 303.npy
```

---

## Problem 5 — No attendance record

Check:

1. Teacher is logged in.
2. Teacher is assigned to the course.
3. Class exists in the timetable.
4. Current time is inside the attendance window.
5. Student face is registered.
6. Recognition succeeds.
7. Attendance session is active.

---

# 🧩 Main Python Files

## `app.py`

This is the main Flask application.

It handles:

* Login
* Admin routes
* Student management
* Teacher management
* Course management
* Timetable
* Teacher dashboard
* Attendance sessions
* Face registration
* Live recognition
* Attendance storage

---

## `database.py`

Responsible for:

* Creating SQLite database
* Creating tables
* Connecting to database
* Initial database setup

---

## `face_engine.py`

Responsible for:

* Loading InsightFace
* Detecting faces
* Generating embeddings
* Saving embeddings
* Loading registered embeddings
* Comparing faces
* Recognizing students

---

# 🔄 Complete System Flow

```text
                         SMART ATTENDANCE SYSTEM
                                  │
                                  ▼
                         ┌──────────────────┐
                         │   Landing Page   │
                         └────────┬─────────┘
                                  │
                ┌─────────────────┼─────────────────┐
                ▼                 ▼                 ▼
             ADMIN             TEACHER           STUDENT
                │                 │                 │
                ▼                 ▼                 ▼
         Manage Students    View Classes       View Attendance
         Manage Teachers          │
         Manage Courses           ▼
         Manage Timetable   Start Attendance
                │                 │
                ▼                 ▼
          Register Face      Open Webcam
                                  │
                                  ▼
                           Detect Face
                                  │
                                  ▼
                         Generate Embedding
                                  │
                                  ▼
                         Compare Embedding
                                  │
                                  ▼
                           Identify Student
                                  │
                                  ▼
                         Mark Attendance
                                  │
                                  ▼
                          SQLite Database
                                  │
                                  ▼
                       Attendance History
```

---

# 🎯 Project Objectives

The main objectives are:

1. Reduce manual attendance work.
2. Automate student identification.
3. Prevent duplicate attendance entries.
4. Maintain digital attendance records.
5. Provide teacher-specific attendance sessions.
6. Restrict attendance according to class timing.
7. Provide an easy-to-use web interface.
8. Demonstrate practical use of AI and computer vision.

---

# 🌟 Advantages

* Automated attendance
* Face-based identification
* No paper attendance
* Local database
* Simple web interface
* Teacher-specific classes
* Duplicate protection
* Attendance history
* AI/computer-vision based
* Suitable for academic demonstration

---

# 🔮 Future Improvements

The project can be extended with:

### 🔐 Security

* Password hashing
* Role-based access control
* Stronger authentication
* Secure session handling

### 🤖 AI

* Liveness detection
* Better face matching
* Multiple-face detection
* Anti-spoofing

### 📊 Analytics

* Student attendance percentage
* Subject-wise percentage
* Monthly reports
* Attendance charts
* Low-attendance alerts

### 📄 Reports

* CSV export
* Excel export
* PDF reports

### 🔔 Notifications

* Low attendance notification
* Absence notification
* Teacher notifications

### ☁️ Deployment

* PostgreSQL/MySQL
* Cloud hosting
* HTTPS
* Centralized database
* Multi-device access

---

# 🔐 Privacy Considerations

This system processes biometric information in the form of face images and face embeddings.

For an academic project:

* Use only consenting participants.
* Keep the dataset private.
* Do not upload student face data publicly.
* Do not commit personal face images to GitHub.
* Protect the database.
* Delete test biometric data when it is no longer needed.

---

# 📚 Learning Outcomes

By building this project, you can learn:

### Python

* Functions
* Modules
* File handling
* NumPy
* Exception handling

### Flask

* Routes
* Templates
* Sessions
* Forms
* JSON responses

### Database

* SQLite
* SQL
* Primary keys
* Foreign keys
* JOIN queries
* Unique constraints

### AI / Computer Vision

* Face detection
* Face recognition
* Face embeddings
* Similarity comparison
* OpenCV
* ONNX Runtime

### Web Development

* HTML
* CSS
* JavaScript
* Webcam API
* Fetch API

### Software Development

* Project structure
* Virtual environments
* Dependency management
* Git/GitHub
* Debugging

---

# 📌 Project Status

### Core Features

* [x] Flask application
* [x] SQLite database
* [x] Admin login
* [x] Student management
* [x] Teacher management
* [x] Course management
* [x] Teacher-course assignment
* [x] Timetable management
* [x] Teacher login
* [x] Teacher dashboard
* [x] Attendance session
* [x] Attendance time restriction
* [x] Class topic
* [x] Student face registration
* [x] Face embedding generation
* [x] Live face recognition
* [x] Automatic attendance marking
* [x] Duplicate attendance protection
* [x] Attendance database storage
* [x] Admin attendance history

### Possible Extensions

* [ ] Complete Student login/dashboard
* [ ] Student attendance percentage
* [ ] CSV/Excel export
* [ ] PDF reports
* [ ] Attendance charts
* [ ] Liveness detection
* [ ] Notifications
* [ ] Advanced analytics

---

# 👨‍💻 Author

**Ajith**

B.Tech — Computer Science & Engineering (AI & ML)

---

# ⭐ Project Purpose

This project was developed as an **academic AI + web development project** to demonstrate how computer vision and face recognition can be integrated with a web-based attendance management system.

It combines:

```text
AI
+
Computer Vision
+
Web Development
+
Database
+
Automation
```

into one practical application.

---

# 📜 License

This project is intended for educational and academic use.

If distributing the project, review the licenses and usage terms of all third-party dependencies and pretrained models. In particular, the InsightFace project distinguishes its library license from the licensing terms of its pretrained models.
