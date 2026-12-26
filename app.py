import os, secrets, sqlite3, traceback, uuid, zipfile
from functools import wraps
from flask import (Flask, render_template, request, redirect, url_for, session,
                   flash, abort, send_from_directory)
from jinja2 import DictLoader
from markupsafe import escape
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "learnlogic_v2.db")
UPLOADS = os.path.join(BASE, "uploads")
KEY_FILE = os.path.join(BASE, "secret.key")
os.makedirs(UPLOADS, exist_ok=True)
if not os.path.exists(KEY_FILE):
    with open(KEY_FILE, "w") as fh:
        fh.write(secrets.token_hex(32))

app = Flask(__name__)
with open(KEY_FILE) as fh:
    app.secret_key = fh.read().strip()
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

SUBJECTS = ["Python", "C Programming", "Java", "DBMS", "English"]
ALLOWED = {"pdf", "ppt", "pptx", "doc", "docx"}
NOTES = [
    ("Python", "Python Basics", "A variable stores a value. for and while repeat code. def creates a function.", "for i in range(3):\n    print(i)"),
    ("C Programming", "C Fundamentals", "Execution starts at main(). Declare variables before use. Arrays start at index 0.", 'printf("Hello");'),
    ("Java", "Java OOP", "A class is a blueprint. Objects are created with new. Code runs on the JVM.", "Student s = new Student();"),
    ("DBMS", "DBMS and SQL", "A primary key identifies a row. Normalization reduces redundancy.", "SELECT name FROM students;"),
    ("English", "English Grammar", "A singular subject takes a singular verb.", "He writes. They write."),
]
LESSONS = [
    ("Variables", "A name that refers to a value.", "x = 5\nprint(x + 2)", "7", "Swap two variables."),
    ("Data Types", "int, float, str and bool.", "print(type(3.5).__name__)", "float", "Convert '25' to int and add 5."),
    ("Loops", "Repeat a block of code.", "for i in range(3):\n    print(i, end='')", "012", "Print the table of 7."),
    ("Functions", "A reusable block of code.", "def sq(n):\n    return n * n\nprint(sq(4))", "16", "Check if a number is even."),
    ("Lists", "An ordered, changeable collection.", "a = [1, 2]\na.append(3)\nprint(len(a))", "3", "Find the largest number."),
]
QUIZ = {  # (question, options, correct index)
    "Python": [("Which keyword defines a function?", ["func", "def", "define"], 1), ("What is 7 // 2?", ["3.5", "4", "3"], 2)],
    "C Programming": [("Which function prints output?", ["printf", "scanf", "gets"], 0), ("Array indexing starts at?", ["1", "0", "-1"], 1)],
    "Java": [("Java source files end with?", [".class", ".java", ".jar"], 1), ("Which keyword creates an object?", ["new", "make", "object"], 0)],
    "DBMS": [("Which key uniquely identifies a row?", ["Foreign", "Primary", "Index"], 1), ("Which command reads data?", ["SELECT", "INSERT", "DROP"], 0)],
    "English": [("Plural of 'child'?", ["childs", "children", "childes"], 1), ("Synonym of 'rapid'?", ["fast", "slow", "late"], 0)],
}

T = {}
T["base"] = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>LearnLogic – Functional Requirements</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
<style>body{background:#f5f5ff}.grad{background:linear-gradient(135deg,#1d4ed8,#7c3aed);color:#fff}
.card{border:0;border-radius:18px;box-shadow:0 8px 24px rgba(79,70,229,.12)}.icon{font-size:2rem;color:#7c3aed}
.btn-main{background:#6d28d9;color:#fff}.btn-main:hover{background:#1d4ed8;color:#fff}</style></head><body>
{% set links=[('index','Home'),('materials','Study Materials'),('quiz','Quiz'),('learn','Python Learning'),('dashboard','Dashboard'),('about','About Us')] %}
<nav class="navbar navbar-expand-lg navbar-dark grad"><div class="container">
<a class="navbar-brand" href="{{ url_for('index') }}"><i class="bi bi-mortarboard-fill"></i> LearnLogic<small class="d-block fs-6">Learn Smart, Think Better!</small></a>
<button class="navbar-toggler" data-bs-toggle="collapse" data-bs-target="#nav" aria-label="Menu"><span class="navbar-toggler-icon"></span></button>
<div class="collapse navbar-collapse" id="nav"><ul class="navbar-nav ms-auto me-3">
{% for end,label in links %}<li class="nav-item"><a class="nav-link" href="{{ url_for(end) }}">{{ label }}</a></li>{% endfor %}
{% if session.admin %}<li class="nav-item"><a class="nav-link" href="{{ url_for('admin') }}">Admin</a></li>{% endif %}</ul>
{% if session.uid %}<form method="post" action="{{ url_for('logout') }}"><input type="hidden" name="csrf" value="{{ csrf_token() }}"><button class="btn btn-light btn-sm">Logout</button></form>
{% else %}<a class="btn btn-outline-light btn-sm me-2" href="{{ url_for('login') }}">Login</a><a class="btn btn-light btn-sm" href="{{ url_for('register') }}">Register</a>{% endif %}
</div></div></nav>
<main class="container py-4">{% for c,m in get_flashed_messages(with_categories=true) %}<div class="alert alert-{{ c }}">{{ m }}</div>{% endfor %}
{% block content %}{% endblock %}</main>
<footer class="grad text-center py-4"><h5><i class="bi bi-mortarboard-fill"></i> LearnLogic</h5><p>Learn Smart, Think Better!<br>Project Team: Python EduCoders</p>
<p>{% for end,label in links %}<a class="link-light mx-2" href="{{ url_for(end) }}">{{ label }}</a>{% endfor %}</p><small>Copyright © 2026 LearnLogic</small></footer>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script></body></html>"""

T["index"] = r"""{% extends "base" %}{% block content %}
<div class="card grad p-5 text-center"><h1>LearnLogic Functional Requirements</h1><p>This page describes the core functionalities of LearnLogic, an interactive educational platform designed to make college learning simple, smart, and organized.</p></div>
<div class="row g-4 mt-1">{% for icon,title,points,end in [
('house','Home Page','Welcome section;Subject navigation;Quick access to materials;Quiz and coding shortcuts;Responsive interface','index'),
('journal-bookmark','Study Materials','Five subjects;PDF, PPT, PPTX, DOC, DOCX;Search and filter;View and download;Title, subject, description','materials'),
('patch-question','Quiz Section','Subject-wise quizzes;Multiple-choice questions;Automatic scoring;Correct answers;Result summary','quiz'),
('code-slash','Python Learning','Beginner tutorials;Variables, types, loops, functions, lists;Sample programs;Practice questions;Interactive activities','learn'),
('shield-lock','Admin Upload System','Secure admin login;Upload form;Edit and delete;File type and size checks;SQLite storage','admin'),
('speedometer2','Student Dashboard','Student profile;Study materials;Subject shortcuts;Quiz scores;Learning progress','dashboard')] %}
<div class="col-md-6 col-lg-4"><div class="card h-100 p-4"><i class="bi bi-{{ icon }} icon"></i><h4>{{ title }}</h4><ul>{% for p in points.split(';') %}<li>{{ p }}</li>{% endfor %}</ul><a class="btn btn-main mt-auto" href="{{ url_for(end) }}">Open</a></div></div>{% endfor %}</div>
<h3 class="mt-5">Technology Stack</h3><div class="row g-3">{% for icon,text in [('filetype-html','Frontend: HTML5, CSS3, JavaScript'),('server','Backend: Python Flask'),('database','Database: SQLite'),('key','Authentication: secure sessions'),('folder','File Storage: server uploads folder'),('phone','Responsive: mobile and desktop')] %}
<div class="col-md-4"><div class="card p-3 h-100"><i class="bi bi-{{ icon }} icon"></i>{{ text }}</div></div>{% endfor %}</div>
<h3 class="mt-4">Goals and Benefits</h3><div class="row g-3">{% for text in ['Easy access to study materials','Organized subject-wise learning','Improved programming knowledge','Interactive self-assessment quizzes','Student-friendly digital learning','Centralized educational resources'] %}
<div class="col-md-4"><div class="card grad p-3 h-100">{{ text }}</div></div>{% endfor %}</div>{% endblock %}"""

T["about"] = r"""{% extends "base" %}{% block content %}<div class="card p-4"><h2>About Us</h2><p>LearnLogic is a BCA college project by Python EduCoders.</p></div>{% endblock %}"""

T["auth"] = r"""{% extends "base" %}{% block content %}<form method="post" class="card p-4 mx-auto" style="max-width:420px"><h3>{{ 'Register' if register else 'Login' }}</h3>
<input type="hidden" name="csrf" value="{{ csrf_token() }}">
{% if register %}<input class="form-control mb-3" name="name" placeholder="Name" minlength="2" required>{% endif %}
<input class="form-control mb-3" type="email" name="email" placeholder="Email" required>
<input class="form-control mb-3" type="password" name="password" placeholder="Password" required {% if register %}minlength="8"{% endif %}>
<button class="btn btn-main">Submit</button></form>{% endblock %}"""

T["cards"] = r"""<div class="row g-3">{% for m in rows %}<div class="col-md-6 col-lg-4"><div class="card p-3 h-100"><span class="badge grad align-self-start">{{ m.subject }}</span>
<h5 class="mt-2 text-break">{{ m.title }}</h5><p class="text-break">{{ m.description }}</p><div class="d-flex gap-2 mt-auto">
{% if m.filename.endswith('.pdf') %}<a class="btn btn-sm btn-outline-primary" target="_blank" href="{{ url_for('get_file', mid=m.id, mode='view') }}">View</a>{% endif %}
<a class="btn btn-sm btn-main" href="{{ url_for('get_file', mid=m.id, mode='download') }}">Download</a>
{% if session.admin %}<a class="btn btn-sm btn-outline-secondary" href="{{ url_for('admin', edit=m.id) }}">Edit</a>{% endif %}</div></div></div>
{% else %}<p>No uploaded files yet.</p>{% endfor %}</div>"""

T["materials"] = r"""{% extends "base" %}{% block content %}<h2>Study Materials</h2>
{% if session.admin %}<a class="btn btn-main mb-3" href="{{ url_for('admin') }}">Add Material</a>{% endif %}
<form class="row g-2 mb-3"><div class="col-md-7"><input class="form-control" name="q" value="{{ q }}" placeholder="Search"></div>
<div class="col-md-3"><select class="form-select" name="subject"><option value="">All subjects</option>{% for s in SUBJECTS %}<option {{ 'selected' if subject == s }}>{{ s }}</option>{% endfor %}</select></div>
<div class="col-md-2 d-grid"><button class="btn btn-main">Filter</button></div></form>
<h4>Study Notes</h4><div class="row g-3 mb-4">{% for sub,title,text,code in notes %}<div class="col-md-6"><div class="card p-3 h-100"><span class="badge grad align-self-start">{{ sub }}</span><h5>{{ title }}</h5>
<details><summary class="btn btn-sm btn-main">Read notes</summary><p class="mt-2">{{ text }}</p><pre class="bg-dark text-light p-3 rounded">{{ code }}</pre></details></div></div>{% endfor %}</div>
<h4>Uploaded Files</h4>{% include "cards" %}{% endblock %}"""

T["admin"] = r"""{% extends "base" %}{% block content %}<h2>Admin Upload System</h2>
<form method="post" action="{{ url_for('admin') }}" enctype="multipart/form-data" class="card p-4 mb-4"><h5>{{ 'Edit' if edit else 'Add' }} Material</h5>
<input type="hidden" name="csrf" value="{{ csrf_token() }}"><input type="hidden" name="id" value="{{ edit.id if edit else '' }}">
<input class="form-control mb-2" name="title" placeholder="Title" value="{{ edit.title if edit else '' }}" required>
<select class="form-select mb-2" name="subject">{% for s in SUBJECTS %}<option {{ 'selected' if edit and edit.subject == s }}>{{ s }}</option>{% endfor %}</select>
<textarea class="form-control mb-2" name="description" placeholder="Description" required>{{ edit.description if edit else '' }}</textarea>
<input class="form-control mb-2" type="file" name="file" accept=".pdf,.ppt,.pptx,.doc,.docx" {{ 'required' if not edit }}><button class="btn btn-main">Save</button></form>
{% for m in rows %}<div class="card p-3 mb-2 d-flex flex-row gap-2 align-items-center"><span class="me-auto">{{ m.title }} ({{ m.subject }})</span><a class="btn btn-sm btn-outline-secondary" href="{{ url_for('admin', edit=m.id) }}">Edit</a>
<form method="post" action="{{ url_for('delete_material', mid=m.id) }}" onsubmit="return confirm('Delete?')"><input type="hidden" name="csrf" value="{{ csrf_token() }}"><button class="btn btn-sm btn-outline-danger">Delete</button></form></div>{% endfor %}{% endblock %}"""

T["quiz"] = r"""{% extends "base" %}{% block content %}<h2>{{ subject }} Quiz</h2>{% for s in SUBJECTS %}<a class="btn btn-sm btn-outline-primary me-1 mb-2" href="{{ url_for('quiz', subject=s) }}">{{ s }}</a>{% endfor %}
{% if score is not none %}<div class="alert alert-info">Score: {{ score }}/{{ questions|length }}</div>{% endif %}
<form method="post"><input type="hidden" name="csrf" value="{{ csrf_token() }}">{% for text,options,correct in questions %}{% set n = loop.index0 %}<div class="card p-3 mb-3"><h6>{{ text }}</h6>
{% for o in options %}<label class="form-check"><input class="form-check-input" type="radio" name="q{{ n }}" value="{{ loop.index0 }}" required {{ 'checked' if answers and answers[n] == loop.index0 }}> {{ o }}</label>{% endfor %}
{% if answers %}<div class="{{ 'text-success' if answers[n] == correct else 'text-danger' }}">Correct answer: {{ options[correct] }}</div>{% endif %}</div>{% endfor %}<button class="btn btn-main">Submit</button></form>{% endblock %}"""

T["learn"] = r"""{% extends "base" %}{% block content %}<h2>Python Learning</h2>{% for name,info,code,output,task in lessons %}<div class="card p-4 mb-3"><h4>{{ name }}</h4><p>{{ info }}</p><pre class="bg-dark text-light p-3 rounded">{{ code }}</pre>
<div class="input-group mb-2"><input class="form-control" placeholder="Predict the output"><button type="button" class="btn btn-main" data-answer="{{ output }}" onclick="this.textContent = this.previousElementSibling.value.trim() === this.dataset.answer ? 'Correct!' : 'Try again'">Check</button></div>
<p><b>Practice:</b> {{ task }}</p><form method="post"><input type="hidden" name="csrf" value="{{ csrf_token() }}"><input type="hidden" name="topic" value="{{ name }}"><button class="btn btn-sm btn-outline-success">Mark complete</button></form></div>{% endfor %}{% endblock %}"""

T["dashboard"] = r"""{% extends "base" %}{% block content %}<h2>Student Dashboard</h2><div class="row g-3 mb-3">
<div class="col-md-6"><form method="post" class="card p-3 h-100"><h5>Profile</h5><input type="hidden" name="csrf" value="{{ csrf_token() }}"><input class="form-control mb-2" name="name" value="{{ user.name }}" minlength="2" required><p>{{ user.email }}</p><button class="btn btn-main">Update</button></form></div>
<div class="col-md-6"><div class="card p-3 h-100"><h5>Learning progress</h5><div class="progress"><div class="progress-bar" style="width:{{ percent }}%">{{ percent }}%</div></div>
<h5 class="mt-3">Quiz results</h5>{% for r in results %}<div>{{ r.subject }}: {{ r.score }}/{{ r.total }}</div>{% else %}<p>No quizzes yet.</p>{% endfor %}</div></div></div>
<div class="mb-3">{% for s in SUBJECTS %}<a class="btn btn-sm btn-outline-primary me-1" href="{{ url_for('materials', subject=s) }}">{{ s }}</a>{% endfor %}</div>
<h4>Latest materials</h4>{% include "cards" %}{% endblock %}"""

app.jinja_env.loader = DictLoader(T)

def sql(query, args=()):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        with con:
            return con.execute(query, args).fetchall()
    finally:
        con.close()

for table in (
    "users(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT, admin INTEGER DEFAULT 0)",
    "materials(id INTEGER PRIMARY KEY, title TEXT, subject TEXT, description TEXT, filename TEXT)",
    "results(id INTEGER PRIMARY KEY, uid INTEGER, subject TEXT, score INTEGER, total INTEGER)",
    "progress(uid INTEGER, topic TEXT, UNIQUE(uid, topic))"):
    sql("CREATE TABLE IF NOT EXISTS " + table)

def csrf_token():
    session.setdefault("csrf", secrets.token_hex(16))
    return session["csrf"]

app.jinja_env.globals.update(csrf_token=csrf_token, SUBJECTS=SUBJECTS)

@app.before_request
def check_csrf():
    if request.method == "POST" and (not session.get("csrf") or request.form.get("csrf") != session["csrf"]):
        flash("The form expired. Please try again.", "warning")
        return redirect(url_for("index"))

@app.errorhandler(Exception)
def show_error(e):
    if isinstance(e, HTTPException):
        return e
    traceback.print_exc()
    return f"<h3>Error</h3><pre>{escape(type(e).__name__)}: {escape(e)}</pre>", 500

def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        if "uid" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*a, **k)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        if not session.get("admin"):
            flash("Admin login required.", "warning")
            return redirect(url_for("login"))
        return f(*a, **k)
    return wrapper

@app.route("/")
def index():
    return render_template("index")

@app.route("/about")
def about():
    return render_template("about")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(name) < 2 or "@" not in email or len(password) < 8:
            flash("Enter a valid name, email and 8+ character password.", "danger")
        elif sql("SELECT 1 FROM users WHERE email=?", (email,)):
            flash("Email already registered.", "danger")
        else:
            sql("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                (name, email, generate_password_hash(password)))
            flash("Registered. Please log in.", "success")
            return redirect(url_for("login"))
    return render_template("auth", register=True)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = sql("SELECT * FROM users WHERE email=?", (request.form.get("email", "").strip().lower(),))
        if u and check_password_hash(u[0]["password"], request.form.get("password", "")):
            session.clear()
            session.update(uid=u[0]["id"], admin=bool(u[0]["admin"]))
            return redirect(url_for("admin" if u[0]["admin"] else "dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("auth", register=False)

@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/materials")
def materials():
    q = request.args.get("q", "")
    subject = request.args.get("subject", "")
    rows = sql("""SELECT * FROM materials WHERE (title LIKE ? OR description LIKE ?)
                  AND (?='' OR subject=?) ORDER BY id DESC""", (f"%{q}%", f"%{q}%", subject, subject))
    notes = [n for n in NOTES if subject in ("", n[0]) and q.lower() in " ".join(n).lower()]
    return render_template("materials", rows=rows, notes=notes, q=q, subject=subject)

def valid_file(f):
    ext = f.filename.rsplit(".", 1)[-1].lower()
    if "." not in f.filename or ext not in ALLOWED:
        return None
    head = f.stream.read(8)
    f.stream.seek(0)
    if ext == "pdf":
        ok = head.startswith(b"%PDF")
    elif ext in ("doc", "ppt"):
        ok = head.startswith(b"\xd0\xcf\x11\xe0")
    else:
        ok = zipfile.is_zipfile(f.stream)
        f.stream.seek(0)
    return ext if ok else None

def remove_file(name):
    path = os.path.join(UPLOADS, name)
    if os.path.isfile(path):
        os.remove(path)

@app.route("/admin", methods=["GET", "POST"])
@admin_required
def admin():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        desc = request.form.get("description", "").strip()
        subject = request.form.get("subject")
        file = request.files.get("file")
        old = sql("SELECT * FROM materials WHERE id=?", (request.form.get("id") or 0,))
        name = old[0]["filename"] if old else None
        if not title or not desc or subject not in SUBJECTS:
            flash("Fill in all fields.", "danger")
            return redirect(url_for("admin"))
        if file and file.filename:
            ext = valid_file(file)
            if not ext:
                flash("Invalid file.", "danger")
                return redirect(url_for("admin"))
            new = f"{uuid.uuid4().hex}.{ext}"
            file.save(os.path.join(UPLOADS, new))
            if name:
                remove_file(name)
            name = new
        if not name:
            flash("Choose a file.", "danger")
        elif old:
            sql("UPDATE materials SET title=?,subject=?,description=?,filename=? WHERE id=?",
                (title, subject, desc, name, old[0]["id"]))
            flash("Material updated.", "success")
        else:
            sql("INSERT INTO materials(title,subject,description,filename) VALUES(?,?,?,?)",
                (title, subject, desc, name))
            flash("Material added.", "success")
        return redirect(url_for("admin"))
    found = sql("SELECT * FROM materials WHERE id=?", (request.args.get("edit", 0),))
    return render_template("admin", edit=found[0] if found else None,
                           rows=sql("SELECT * FROM materials ORDER BY id DESC"))

@app.post("/admin/delete/<int:mid>")
@admin_required
def delete_material(mid):
    for m in sql("SELECT filename FROM materials WHERE id=?", (mid,)):
        remove_file(m["filename"])
    sql("DELETE FROM materials WHERE id=?", (mid,))
    return redirect(url_for("admin"))

@app.route("/materials/<int:mid>/<mode>")
def get_file(mid, mode):
    m = sql("SELECT * FROM materials WHERE id=?", (mid,))
    if not m or mode not in ("view", "download"):
        abort(404)
    ext = m[0]["filename"].rsplit(".", 1)[-1]
    return send_from_directory(UPLOADS, m[0]["filename"], as_attachment=mode == "download",
                               download_name=f"material-{mid}.{ext}")

@app.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz():
    subject = request.args.get("subject", "Python")
    if subject not in QUIZ:
        abort(404)
    questions, answers, score = QUIZ[subject], None, None
    if request.method == "POST":
        answers = [request.form.get(f"q{i}", -1, type=int) for i in range(len(questions))]
        score = sum(a == q[2] for a, q in zip(answers, questions))
        sql("INSERT INTO results(uid,subject,score,total) VALUES(?,?,?,?)",
            (session["uid"], subject, score, len(questions)))
    return render_template("quiz", subject=subject, questions=questions, answers=answers, score=score)

@app.route("/python", methods=["GET", "POST"])
def learn():
    if request.method == "POST":
        if "uid" not in session:
            flash("Log in to save progress.", "warning")
            return redirect(url_for("login"))
        topic = request.form.get("topic")
        if topic in [x[0] for x in LESSONS]:
            sql("INSERT OR IGNORE INTO progress VALUES(?,?)", (session["uid"], topic))
            flash(f"{topic} completed.", "success")
        return redirect(url_for("learn"))
    return render_template("learn", lessons=LESSONS)

@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    uid = session["uid"]
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if len(name) >= 2:
            sql("UPDATE users SET name=? WHERE id=?", (name, uid))
        return redirect(url_for("dashboard"))
    users = sql("SELECT * FROM users WHERE id=?", (uid,))
    if not users:
        session.clear()
        return redirect(url_for("login"))
    done = sql("SELECT COUNT(*) FROM progress WHERE uid=?", (uid,))[0][0]
    return render_template("dashboard", user=users[0], percent=done * 100 // len(LESSONS),
        results=sql("SELECT * FROM results WHERE uid=? ORDER BY id DESC LIMIT 10", (uid,)),
        rows=sql("SELECT * FROM materials ORDER BY id DESC LIMIT 6"))

if __name__ == "__main__":
    if not sql("SELECT 1 FROM users WHERE admin=1"):
        password = secrets.token_urlsafe(9)
        sql("INSERT INTO users(name,email,password,admin) VALUES('Admin',?,?,1)",
            ("admin@learnlogic.local", generate_password_hash(password)))
        print("Admin email: admin@learnlogic.local")
        print("Admin password:", password)
    app.run()