from flask import Flask, render_template, request, redirect, session
from flask_mysqldb import MySQL
import MySQLdb.cursors
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secretkey"

app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root"
app.config["MYSQL_PASSWORD"] = "root123"
app.config["MYSQL_DB"] = "student_tasks"

mysql = MySQL(app)

# ---------------- HOME REDIRECT ----------------
@app.route("/")
def home():
    return redirect("/register")

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO users(username,password) VALUES(%s,%s)",(username,password))
        mysql.connection.commit()
        return redirect("/login")
    return render_template("register.html")

# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cur.execute("SELECT * FROM users WHERE username=%s AND password=%s",(username,password))
        user = cur.fetchone()

        if user:
            session["id"] = user["id"]
            return redirect("/dashboard")
    return render_template("login.html")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "id" in session:
        return render_template("dashboard.html")
    return redirect("/login")

# ---------------- ADD TASK ----------------
@app.route("/add_task", methods=["GET","POST"])
def add_task():
    if "id" not in session:
        return redirect("/login")

    if request.method == "POST":
        cur = mysql.connection.cursor()
        cur.execute("""
        INSERT INTO tasks(user_id,task_name,description,task_date,task_time,priority)
        VALUES(%s,%s,%s,%s,%s,%s)
        """,(session["id"],
             request.form["name"],
             request.form["desc"],
             request.form["date"],
             request.form["time"],
             request.form["priority"]))
        mysql.connection.commit()
        return redirect("/pending")
    return render_template("add_task.html")

# ---------------- PENDING ----------------
@app.route("/pending")
def pending():
    if "id" not in session:
        return redirect("/login")

    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM tasks WHERE user_id=%s AND status='Pending' ORDER BY priority DESC",(session["id"],))
    tasks = cur.fetchall()
    return render_template("pending.html",tasks=tasks)

# ---------------- COMPLETED ----------------
@app.route("/completed")
def completed():
    if "id" not in session:
        return redirect("/login")

    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM tasks WHERE user_id=%s AND status='Completed'",(session["id"],))
    tasks = cur.fetchall()
    return render_template("completed.html",tasks=tasks)

# ---------------- COMPLETE TASK ----------------
@app.route("/complete/<int:id>")
def complete(id):
    if "id" not in session:
        return redirect("/login")

    cur = mysql.connection.cursor()
    cur.execute("UPDATE tasks SET status='Completed', completed_at=%s WHERE id=%s",(datetime.now(),id))
    mysql.connection.commit()
    return redirect("/completed")

# ---------------- ADD NOTE ----------------
@app.route("/add_note/<int:id>", methods=["POST"])
def add_note(id):
    if "id" not in session:
        return redirect("/login")

    note = request.form.get("note")
    cur = mysql.connection.cursor()
    cur.execute("UPDATE tasks SET notes=%s WHERE id=%s AND user_id=%s",(note,id,session["id"]))
    mysql.connection.commit()
    return redirect("/pending")

# ---------------- UPDATE PROGRESS ----------------
@app.route("/update_progress/<int:id>", methods=["POST"])
def update_progress(id):
    if "id" not in session:
        return redirect("/login")

    progress = request.form.get("progress")
    cur = mysql.connection.cursor()
    cur.execute("UPDATE tasks SET progress=%s WHERE id=%s AND user_id=%s",(progress,id,session["id"]))
    mysql.connection.commit()
    return redirect("/pending")

# ---------------- EFFICIENCY ----------------
@app.route("/efficiency")
def efficiency():
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    # Fetch dates and completion percentages
    cur.execute("""
        SELECT DATE(task_date) as t_date, 
               AVG(COALESCE(progress,0)) as avg_progress
        FROM tasks
        WHERE user_id=%s
        GROUP BY DATE(task_date)
        ORDER BY DATE(task_date)
    """, (session["id"],))
    
    data = cur.fetchall()
    
    dates = [row['t_date'].strftime('%Y-%m-%d') for row in data]
    progress = [row['avg_progress'] for row in data]
    
    return render_template("efficiency.html", dates=dates, progress=progress)

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

if __name__ == "__main__":
    app.run(debug=True)