from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3, os, csv, io
from datetime import datetime 
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
DB = os.path.join(app.root_path, "Reimvibe.db")
UPLOAD_DIR = os.path.join(app.root_path, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MODULES = {
 "Users": ["User List", "Add User", "Edit User", "User Details", "Roles & Permissions"],
 "Fees": ["Fees Dashboard", "Fees Structure", "Fees Collection", "Fees Receipt", "Pending Fees", "Fees History"],
 "Homework": ["Homework Dashboard", "Homework List", "Add Homework", "Edit Homework", "Homework Details", "Homework Submission List", "Review Submission", "Marks & Feedback"],
 "Examination": ["Examination Dashboard", "Exam List", "Add Examination", "Exam Schedule", "Old Question Papers", "Upload Old Papers", "Examination Results"],
 "Reports": ["Reports Dashboard", "Student Reports", "Fees Reports", "Homework Reports", "Examination Reports", "Export Reports"],
 "Settings": ["Admin Profile", "Edit Profile", "Change Password", "College Settings", "Notification Settings", "Database Backup"]
}
TABLES = {
 "Users": ("users", ["name","email","role","status"]),
 "Fees": ("fees", ["student_name","class_name","amount","paid","due_date"]),
 "Homework": ("homework", ["title","subject","class_name","due_date","description"]),
 "Examination": ("exams", ["exam_name","subject","class_name","exam_date","total_marks"]),
}
def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,email TEXT UNIQUE,password TEXT,role TEXT,status TEXT DEFAULT 'Active');
    CREATE TABLE IF NOT EXISTS fees(id INTEGER PRIMARY KEY AUTOINCREMENT,student_name TEXT,class_name TEXT,amount REAL,paid REAL,due_date TEXT);
    CREATE TABLE IF NOT EXISTS homework(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,subject TEXT,class_name TEXT,due_date TEXT,description TEXT);
    CREATE TABLE IF NOT EXISTS exams(id INTEGER PRIMARY KEY AUTOINCREMENT,exam_name TEXT,subject TEXT,class_name TEXT,exam_date TEXT,total_marks INTEGER);
    CREATE TABLE IF NOT EXISTS papers(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,filename TEXT,uploaded_at TEXT);
    CREATE TABLE IF NOT EXISTS activities(id INTEGER PRIMARY KEY AUTOINCREMENT,activity TEXT,created_at TEXT);
    """)
    if not con.execute("SELECT id FROM users WHERE email='sarvaiyasanjivani@gmail.com'").fetchone():
        con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                    ("Sarvaiya Sanjivani Admin","sarvaiyasanjivani@gmail.com",generate_password_hash("s@njiv@ni20@"),"Admin"))
    con.commit(); con.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session: return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def log_activity(msg):
    con=db(); con.execute("INSERT INTO activities(activity,created_at) VALUES(?,?)",(msg,datetime.now().strftime("%d %b %Y, %I:%M %p"))); con.commit(); con.close()

@app.context_processor
def inject():
    return {"modules": MODULES, "school": "Northstar School"}

@app.route("/")
def home():
    return redirect(url_for("dashboard") if session.get("user_id") else url_for("login"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        con=db(); user=con.execute("SELECT * FROM users WHERE email=?",(request.form.get("email","").strip(),)).fetchone(); con.close()
        if user and check_password_hash(user["password"],request.form.get("password","")):
            session["user_id"]=user["id"]; session["name"]=user["name"]; session["role"]=user["role"]
            log_activity("Admin signed in"); return redirect(url_for("dashboard"))
        flash("Invalid email or password.","error")
    return render_template("login.html")

@app.route("/forgot-password", methods=["GET","POST"])
def forgot():
    if request.method=="POST":
        flash("If the account exists, contact your system administrator to reset its password.","info")
    return render_template("auth.html", title="Forgot Password", mode="forgot")

@app.route("/reset-password", methods=["GET","POST"])
def reset():
    if request.method=="POST":
        email=request.form.get("email",""); new=request.form.get("password","")
        con=db(); cur=con.execute("UPDATE users SET password=? WHERE email=?",(generate_password_hash(new),email)); con.commit(); con.close()
        flash("Password updated if that email exists. Please sign in.","success")
        return redirect(url_for("login"))
    return render_template("auth.html",title="Reset Password",mode="reset")

@app.route("/logout", methods=["GET","POST"])
@login_required
def logout():
    if request.method=="POST":
        log_activity("Admin signed out"); session.clear(); return redirect(url_for("login"))
    return render_template("auth.html",title="Logout Confirmation",mode="logout")

@app.route("/dashboard")
@login_required
def dashboard():
    con=db()
    stats={
      "Total Students": con.execute("SELECT COUNT(*) FROM fees").fetchone()[0],
      "Total Teachers": con.execute("SELECT COUNT(*) FROM users WHERE role='Teacher'").fetchone()[0],
      "Total Users": con.execute("SELECT COUNT(*) FROM users").fetchone()[0],
      "Total Fees": con.execute("SELECT COALESCE(SUM(amount),0) FROM fees").fetchone()[0],
      "Pending Fees": con.execute("SELECT COALESCE(SUM(amount-paid),0) FROM fees").fetchone()[0],
      "Homework": con.execute("SELECT COUNT(*) FROM homework").fetchone()[0],
      "Upcoming Exams": con.execute("SELECT COUNT(*) FROM exams WHERE exam_date>=date('now')").fetchone()[0]
    }
    activities=con.execute("SELECT * FROM activities ORDER BY id DESC LIMIT 6").fetchall()
    con.close()
    return render_template("dashboard.html",stats=stats,activities=activities)

@app.route("/section/<module>/<page>", methods=["GET","POST"])
@login_required
def section(module,page):
    if module not in MODULES or page not in MODULES[module]: return "Page not found",404
    table, fields = TABLES.get(module, (None, []))
    if module=="Settings":
        if page=="Database Backup":
            if request.method=="POST": return send_file(DB,as_attachment=True,download_name="northstar_backup.db")
        if page=="Change Password" and request.method=="POST":
            con=db(); con.execute("UPDATE users SET password=? WHERE id=?",(generate_password_hash(request.form["password"]),session["user_id"])); con.commit(); con.close(); flash("Password changed.","success")
        if page in ("Admin Profile","Edit Profile") and request.method=="POST":
            con=db(); con.execute("UPDATE users SET name=?,email=? WHERE id=?",(request.form["name"],request.form["email"],session["user_id"])); con.commit(); con.close(); session["name"]=request.form["name"]; flash("Profile updated.","success")
        return render_template("section.html",module=module,page=page,rows=[],fields=[])
    if module=="Reports":
        con=db()
        report_rows=[]
        if page=="Student Reports": report_rows=con.execute("SELECT student_name,class_name,amount,paid FROM fees").fetchall()
        elif page=="Fees Reports": report_rows=con.execute("SELECT * FROM fees").fetchall()
        elif page=="Homework Reports": report_rows=con.execute("SELECT * FROM homework").fetchall()
        elif page=="Examination Reports": report_rows=con.execute("SELECT * FROM exams").fetchall()
        con.close()
        if page=="Export Reports":
            return render_template("section.html",module=module,page=page,rows=[],fields=[])
        return render_template("section.html",module=module,page=page,rows=report_rows,fields=list(report_rows[0].keys()) if report_rows else [])
    if module=="Examination" and page=="Upload Old Papers":
        if request.method=="POST" and "file" in request.files:
            f=request.files["file"]
            if f.filename:
                filename=secure_filename(f.filename); f.save(os.path.join(UPLOAD_DIR,filename))
                con=db(); con.execute("INSERT INTO papers(title,filename,uploaded_at) VALUES(?,?,?)",(request.form.get("title") or filename,filename,datetime.now().isoformat())); con.commit(); con.close(); flash("Paper uploaded.","success")
        con=db(); rows=con.execute("SELECT * FROM papers ORDER BY id DESC").fetchall(); con.close()
        return render_template("section.html",module=module,page=page,rows=rows,fields=["title","filename","uploaded_at"])
    if table:
        con=db()
        if request.method=="POST":
            vals=[request.form.get(f,"") for f in fields]
            if request.form.get("record_id"):
                con.execute(f"UPDATE {table} SET "+",".join(f+"=?" for f in fields)+" WHERE id=?",vals+[request.form["record_id"]])
                log_activity(f"Updated {module} record")
            else:
                con.execute(f"INSERT INTO {table}("+",".join(fields)+") VALUES("+",".join("?" for _ in fields)+")",vals)
                log_activity(f"Added {module} record")
            con.commit()
        rows=con.execute(f"SELECT * FROM {table} ORDER BY id DESC").fetchall(); con.close()
        return render_template("section.html",module=module,page=page,rows=rows,fields=fields)
    return render_template("section.html",module=module,page=page,rows=[],fields=[])

@app.route("/delete/<module>/<int:record_id>", methods=["POST"])
@login_required
def delete_record(module,record_id):
    if module not in TABLES: return redirect(url_for("dashboard"))
    table,_=TABLES[module]; con=db(); con.execute(f"DELETE FROM {table} WHERE id=?",(record_id,)); con.commit(); con.close()
    log_activity(f"Deleted {module} record"); flash("Record deleted.","success")
    return redirect(request.referrer or url_for("dashboard"))

@app.route("/export/<kind>")
@login_required
def export(kind):
    table={"users":"users","fees":"fees","homework":"homework","exams":"exams"}.get(kind)
    if not table: return "Invalid export",400
    con=db(); rows=con.execute(f"SELECT * FROM {table}").fetchall(); con.close()
    output=io.StringIO(); writer=csv.writer(output)
    if rows:
        writer.writerow(rows[0].keys())
        for r in rows: writer.writerow(list(r))
    mem=io.BytesIO(output.getvalue().encode("utf-8-sig")); mem.seek(0)
    return send_file(mem,mimetype="text/csv",as_attachment=True,download_name=f"northstar_{kind}.csv")

if __name__=="__main__":
    init_db()
    app.run(host="0.0.0.0",port=5000,debug=True)
