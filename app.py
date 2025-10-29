from flask import Flask, request, jsonify, render_template_string, send_file
import sqlite3
import json
from datetime import datetime
import io

app = Flask(__name__)
DATABASE = 'students.db'

# ---------- DATABASE ----------
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            grade INTEGER NOT NULL,
            section TEXT NOT NULL,
            contact TEXT NOT NULL,
            date_registered TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# ---------- API ROUTES ----------
@app.route('/student', methods=['POST'])
def add_student():
    data = request.get_json()
    if not all(k in data for k in ('name', 'grade', 'section', 'contact')):
        return jsonify({'error': 'Missing required fields'}), 400
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO students (name, grade, section, contact, date_registered)
        VALUES (?, ?, ?, ?, ?)
    ''', (data['name'], data['grade'], data['section'], data['contact'], datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    student_id = cursor.lastrowid
    conn.close()
    return jsonify({'message': 'Student added', 'id': student_id}), 201

@app.route('/students', methods=['GET'])
def get_all_students():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM students ORDER BY id DESC')
    students = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(students)

@app.route('/student/<int:id>', methods=['GET'])
def get_student(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM students WHERE id = ?', (id,))
    student = cursor.fetchone()
    conn.close()
    if student:
        return jsonify(dict(student))
    return jsonify({'error': 'Not found'}), 404

@app.route('/student/<int:id>', methods=['PUT'])
def update_student(id):
    data = request.get_json()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM students WHERE id = ?', (id,))
    s = cursor.fetchone()
    if not s:
        conn.close()
        return jsonify({'error': 'Not found'}), 404
    cursor.execute('''
        UPDATE students
        SET name=?, grade=?, section=?, contact=?
        WHERE id=?
    ''', (data.get('name', s['name']), data.get('grade', s['grade']),
          data.get('section', s['section']), data.get('contact', s['contact']), id))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Updated'})

@app.route('/student/<int:id>', methods=['DELETE'])
def delete_student(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM students WHERE id=?', (id,))
    conn.commit()
    rows = cursor.rowcount
    conn.close()
    if rows:
        return jsonify({'message': 'Deleted'})
    return jsonify({'error': 'Not found'}), 404

@app.route('/students/count')
def count_students():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) as count FROM students')
    count = cursor.fetchone()['count']
    conn.close()
    return jsonify({'count': count})

@app.route('/students/export')
def export_students():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM students')
    students = [dict(row) for row in cursor.fetchall()]
    conn.close()
    data = json.dumps(students, indent=2)
    buf = io.BytesIO(data.encode('utf-8'))
    buf.seek(0)
    return send_file(buf, mimetype='application/json',
                     as_attachment=True,
                     download_name=f'students_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')

# ---------- FRONTEND ----------
@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

# ---------- TAILWIND UI ----------
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang='en'>
<head>
<meta charset='UTF-8'>
<meta name='viewport' content='width=device-width, initial-scale=1.0'>
<title>Student Dashboard</title>
<script src='https://cdn.tailwindcss.com'></script>
<script src='https://unpkg.com/feather-icons'></script>
<style>
  body { background: #f1f5f9; font-family: Inter, sans-serif; }
  .fade { transition: all 0.3s ease; }
</style>
</head>
<body class='min-h-screen flex'>

<!-- Sidebar -->
<aside class='w-64 bg-slate-900 text-white flex flex-col p-5'>
  <h1 class='text-2xl font-bold mb-8 flex items-center space-x-2'>
    <i data-feather='layers'></i><span>Student DB</span>
  </h1>
  <nav class='space-y-3'>
    <a href='#' class='block text-slate-300 hover:text-white'>Dashboard</a>
    <a href='#' class='block text-slate-300 hover:text-white'>Add Student</a>
    <a href='#' class='block text-slate-300 hover:text-white'>Export Data</a>
  </nav>
  <div class='mt-auto text-sm text-slate-500 pt-5 border-t border-slate-700'>
    &copy; 2025 StudentSys
  </div>
</aside>

<!-- Main -->
<main class='flex-1 p-6'>

  <div class='flex justify-between items-center mb-6'>
    <h2 class='text-3xl font-bold text-slate-800'>Student Records</h2>
    <button onclick='exportStudents()' class='px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded shadow'>
      <i data-feather='download'></i> Export
    </button>
  </div>

  <!-- Search + Add -->
  <div class='flex justify-between items-center mb-4'>
    <input id='searchInput' type='text' placeholder='Search student...' class='px-4 py-2 border rounded w-1/3 focus:outline-none focus:ring focus:ring-indigo-300'>
    <button onclick='openAddModal()' class='px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded shadow flex items-center space-x-2'>
      <i data-feather='plus'></i><span>Add Student</span>
    </button>
  </div>

  <!-- Count -->
  <div class='mb-4'>
    <span class='text-slate-700 font-semibold'>Total Students: </span>
    <span id='studentCount' class='text-indigo-600 font-bold'>0</span>
  </div>

  <!-- Grid of Students -->
  <div id='studentGrid' class='grid md:grid-cols-3 sm:grid-cols-2 gap-4'></div>

</main>

<!-- Add/Edit Modal -->
<div id='modal' class='fixed inset-0 bg-black bg-opacity-50 hidden fade justify-center items-center'>
  <div class='bg-white rounded-lg w-96 p-6 shadow-xl'>
    <h3 id='modalTitle' class='text-xl font-semibold mb-4 text-slate-800'>Add Student</h3>
    <form id='studentForm' class='space-y-3'>
      <input type='hidden' id='editId'>
      <input id='name' type='text' placeholder='Name' class='w-full border px-3 py-2 rounded' required>
      <input id='grade' type='number' placeholder='Year' class='w-full border px-3 py-2 rounded' required>
      <input id='section' type='text' placeholder='Section' class='w-full border px-3 py-2 rounded' required>
      <input id='contact' type='text' placeholder='Contact' class='w-full border px-3 py-2 rounded' required>
      <div class='flex justify-end space-x-2 pt-3'>
        <button type='button' onclick='closeModal()' class='px-4 py-2 border rounded text-slate-600'>Cancel</button>
        <button type='submit' class='px-4 py-2 bg-indigo-600 text-white rounded'>Save</button>
      </div>
    </form>
  </div>
</div>

<script>
let editing = false;
document.addEventListener('DOMContentLoaded', () => {
  feather.replace();
  loadStudents();
  updateCount();
  document.getElementById('studentForm').addEventListener('submit', saveStudent);
  document.getElementById('searchInput').addEventListener('input', e => searchStudents(e.target.value));
});

async function loadStudents() {
  const res = await fetch('/students');
  const students = await res.json();
  renderStudents(students);
}
function renderStudents(students) {
  const grid = document.getElementById('studentGrid');
  if (students.length === 0) {
    grid.innerHTML = "<p class='col-span-3 text-center text-slate-500'>No students found.</p>";
    return;
  }
  grid.innerHTML = students.map(s => `
    <div class='bg-white p-4 rounded-lg shadow hover:shadow-lg transition relative'>
      <h4 class='font-semibold text-lg text-slate-800'>${s.name}</h4>
      <p class='text-slate-600 text-sm mt-1'>Year: ${s.grade}, Section: ${s.section}</p>
      <p class='text-slate-500 text-sm mt-1'>📞 ${s.contact}</p>
      <p class='text-slate-400 text-xs mt-1'>Reg: ${new Date(s.date_registered).toLocaleDateString()}</p>
      <div class='absolute top-2 right-2 flex space-x-2'>
        <button onclick='editStudent(${s.id})' class='text-indigo-500 hover:text-indigo-700'><i data-feather="edit-2"></i></button>
        <button onclick='deleteStudent(${s.id})' class='text-rose-500 hover:text-rose-700'><i data-feather="trash-2"></i></button>
      </div>
    </div>`).join('');
  feather.replace();
}
async function updateCount() {
  const res = await fetch('/students/count');
  const data = await res.json();
  document.getElementById('studentCount').textContent = data.count;
}
function openAddModal() {
  editing = false;
  document.getElementById('modalTitle').textContent = 'Add Student';
  document.getElementById('studentForm').reset();
  document.getElementById('modal').classList.remove('hidden');
  document.getElementById('modal').classList.add('flex');
}
function closeModal() {
  document.getElementById('modal').classList.add('hidden');
  document.getElementById('modal').classList.remove('flex');
}
async function saveStudent(e) {
  e.preventDefault();
  const id = document.getElementById('editId').value;
  const data = {
    name: name.value, grade: parseInt(grade.value),
    section: section.value, contact: contact.value
  };
  const method = editing ? 'PUT' : 'POST';
  const url = editing ? `/student/${id}` : '/student';
  await fetch(url, { method, headers: {'Content-Type':'application/json'}, body: JSON.stringify(data) });
  closeModal();
  loadStudents(); updateCount();
}
async function editStudent(id) {
  const res = await fetch(`/student/${id}`);
  const s = await res.json();
  editing = true;
  editId.value = s.id; name.value = s.name; grade.value = s.grade; section.value = s.section; contact.value = s.contact;
  document.getElementById('modalTitle').textContent = 'Edit Student';
  document.getElementById('modal').classList.remove('hidden');
  document.getElementById('modal').classList.add('flex');
}
async function deleteStudent(id) {
  if (!confirm('Delete this student?')) return;
  await fetch(`/student/${id}`, { method: 'DELETE' });
  loadStudents(); updateCount();
}
async function searchStudents(name) {
  const res = await fetch(`/students/search?name=${encodeURIComponent(name)}`);
  const students = await res.json();
  renderStudents(students);
}
function exportStudents() {
  window.location.href = '/students/export';
}
</script>
</body>
</html>
"""

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
