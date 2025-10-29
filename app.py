from flask import Flask, request, jsonify, render_template_string, send_file
import sqlite3, json, io
from datetime import datetime

app = Flask(__name__)
DB = "students.db"

# ---------- DATABASE ----------
def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            grade INTEGER NOT NULL,
            section TEXT NOT NULL,
            contact TEXT NOT NULL,
            date_registered TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

# ---------- API ----------
@app.route("/student", methods=["POST"])
def add_student():
    d = request.get_json()
    if not all(k in d for k in ("name", "grade", "section", "contact")):
        return jsonify({"error": "Missing fields"}), 400
    conn = db()
    conn.execute(
        "INSERT INTO students(name,grade,section,contact,date_registered) VALUES(?,?,?,?,?)",
        (d["name"], d["grade"], d["section"], d["contact"], datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Added"}), 201

@app.route("/students", methods=["GET"])
def students():
    conn = db()
    s = [dict(r) for r in conn.execute("SELECT * FROM students ORDER BY id DESC")]
    conn.close()
    return jsonify(s)

@app.route("/student/<int:i>", methods=["GET"])
def student(i):
    conn = db()
    c = conn.execute("SELECT * FROM students WHERE id=?", (i,))
    s = c.fetchone()
    conn.close()
    return jsonify(dict(s)) if s else (jsonify({"error":"Not found"}), 404)

@app.route("/student/<int:i>", methods=["PUT"])
def update(i):
    d = request.get_json()
    conn = db()
    c = conn.execute("SELECT * FROM students WHERE id=?", (i,))
    s = c.fetchone()
    if not s:
        return jsonify({"error":"Not found"}), 404
    conn.execute(
        "UPDATE students SET name=?,grade=?,section=?,contact=? WHERE id=?",
        (d.get("name", s["name"]), d.get("grade", s["grade"]),
         d.get("section", s["section"]), d.get("contact", s["contact"]), i)
    )
    conn.commit()
    conn.close()
    return jsonify({"message":"Updated"})

@app.route("/student/<int:i>", methods=["DELETE"])
def delete(i):
    conn = db()
    cur = conn.execute("DELETE FROM students WHERE id=?", (i,))
    conn.commit()
    ok = cur.rowcount
    conn.close()
    return jsonify({"message":"Deleted"} if ok else {"error":"Not found"})

@app.route("/students/count")
def count():
    conn = db()
    n = conn.execute("SELECT COUNT(*) c FROM students").fetchone()["c"]
    conn.close()
    return jsonify({"count": n})

@app.route("/students/export")
def export():
    conn = db()
    data = [dict(r) for r in conn.execute("SELECT * FROM students")]
    conn.close()
    j = json.dumps(data, indent=2)
    buf = io.BytesIO(j.encode())
    buf.seek(0)
    return send_file(buf, mimetype="application/json", as_attachment=True, download_name="students.json")

@app.route("/")
def index():
    return render_template_string(HTML)

# ---------- NEW FRONTEND (Modern Dashboard) ----------
HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Student Dashboard</title>
<style>
  body {
    margin: 0;
    font-family: 'Poppins', sans-serif;
    background-color: #f5f6fa;
    color: #222;
  }
  header {
    background-color: #3949ab;
    color: white;
    padding: 1rem 2rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  header h1 {
    font-size: 1.5rem;
    margin: 0;
  }
  main {
    display: grid;
    grid-template-columns: 280px 1fr;
    height: calc(100vh - 64px);
  }
  aside {
    background-color: #303f9f;
    color: white;
    padding: 2rem 1.5rem;
    display: flex;
    flex-direction: column;
    gap: 1rem;
  }
  aside input, aside button {
    width: 100%;
    padding: .7rem;
    border: none;
    border-radius: 6px;
  }
  aside input {
    background-color: #5c6bc0;
    color: white;
  }
  aside input::placeholder { color: #ddd; }
  aside button {
    background-color: #ffca28;
    color: #222;
    font-weight: 600;
    cursor: pointer;
  }
  section {
    padding: 2rem;
    overflow-y: auto;
  }
  .student-card {
    background: white;
    border-radius: 8px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    padding: 1rem 1.5rem;
    margin-bottom: 1rem;
    transition: transform .2s ease;
  }
  .student-card:hover { transform: translateY(-2px); }
  .student-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .student-header h3 {
    margin: 0;
    font-size: 1.1rem;
  }
  .actions button {
    border: none;
    background: none;
    cursor: pointer;
    color: #3949ab;
    font-size: 1.2rem;
  }
  footer {
    text-align: center;
    background-color: #3949ab;
    color: white;
    padding: .5rem;
    font-size: .9rem;
  }
  #modal {
    position: fixed; inset: 0;
    display: none;
    justify-content: center; align-items: center;
    background: rgba(0,0,0,0.5);
  }
  #modalContent {
    background: white;
    padding: 2rem;
    border-radius: 8px;
    width: 320px;
  }
  #modalContent input, #modalContent button {
    width: 100%; margin-bottom: .7rem; padding: .6rem;
    border-radius: 6px; border: 1px solid #ccc;
  }
  #modalContent button {
    background: #3949ab; color: white; border: none; cursor: pointer; font-weight: 600;
  }
  .top-bar {
    display: flex;
    justify-content: space-between;
    margin-bottom: 1rem;
  }
  .top-bar input {
    width: 50%;
    padding: .6rem;
    border: 1px solid #ccc;
    border-radius: 6px;
  }
</style>
</head>
<body>

<header>
  <h1>Student Dashboard</h1>
  <div>Total: <strong id="count">0</strong></div>
</header>

<main>
  <aside>
    <h2>Add Student</h2>
    <input id="name" placeholder="Full Name">
    <input id="grade" type="number" placeholder="Year">
    <input id="section" placeholder="Section">
    <input id="contact" placeholder="Contact">
    <button onclick="add()">Add</button>
    <hr style="border-color:rgba(255,255,255,0.2)">
    <input id="search" placeholder="Search..." oninput="search(this.value)">
    <button style="background:#ff7043;color:white" onclick="exportData()">Export JSON</button>
  </aside>

  <section>
    <div class="top-bar">
      <h2>Students</h2>
    </div>
    <div id="list"><p>Loading students...</p></div>
  </section>
</main>

<footer>&copy; 2025 Student Management System</footer>

<div id="modal">
  <div id="modalContent">
    <h3>Edit Student</h3>
    <input id="ename">
    <input id="egrade" type="number">
    <input id="esection">
    <input id="econtact">
    <button onclick="saveEdit()">Save</button>
  </div>
</div>

<script>
let editId = null;
async function load() {
  const res = await fetch('/students');
  const data = await res.json();
  render(data);
  const c = await fetch('/students/count');
  const n = await c.json();
  document.getElementById('count').textContent = n.count;
}
function render(data) {
  const list = document.getElementById('list');
  if (!data.length) { list.innerHTML = "<p>No students yet.</p>"; return; }
  list.innerHTML = data.map(s => `
    <div class="student-card">
      <div class="student-header">
        <h3>${s.name}</h3>
        <div class="actions">
          <button onclick="edit(${s.id})">✏️</button>
          <button onclick="remove(${s.id})">🗑️</button>
        </div>
      </div>
      <div>Grade: ${s.grade} | Section: ${s.section}</div>
      <div>📞 ${s.contact}</div>
      <small>Registered: ${new Date(s.date_registered).toLocaleDateString()}</small>
    </div>
  `).join('');
}
async function add() {
  const d = { name:name.value, grade:parseInt(grade.value), section:section.value, contact:contact.value };
  if (!d.name || !d.grade || !d.section || !d.contact) return alert("Fill all fields");
  await fetch('/student', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(d)});
  name.value=grade.value=section.value=contact.value="";
  load();
}
async function remove(id) {
  if (!confirm("Delete this student?")) return;
  await fetch(`/student/${id}`, {method:'DELETE'});
  load();
}
async function edit(id) {
  const res = await fetch(`/student/${id}`);
  const s = await res.json();
  editId = s.id;
  ename.value = s.name; egrade.value = s.grade; esection.value = s.section; econtact.value = s.contact;
  document.getElementById('modal').style.display='flex';
}
async function saveEdit() {
  const d = { name:ename.value, grade:parseInt(egrade.value), section:esection.value, contact:econtact.value };
  await fetch(`/student/${editId}`, {method:'PUT', headers:{'Content-Type':'application/json'}, body:JSON.stringify(d)});
  document.getElementById('modal').style.display='none';
  load();
}
function search(q) {
  if (!q) return load();
  fetch('/students').then(r=>r.json()).then(d=>{
    render(d.filter(s=>s.name.toLowerCase().includes(q.toLowerCase())));
  });
}
function exportData() { window.location.href='/students/export'; }
load();
</script>

</body>
</html>
"""

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
