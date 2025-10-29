from flask import Flask, request, jsonify, render_template_string, send_file
import json
from datetime import datetime
import io

app = Flask(__name__)

# ---------- IN-MEMORY DATABASE ----------
students = []
next_id = 1

# ---------- API ROUTES ----------
@app.route('/student', methods=['POST'])
def add_student():
    global next_id
    data = request.get_json()
    if not all(k in data for k in ('name', 'grade', 'section', 'contact')):
        return jsonify({'error': 'Missing required fields'}), 400
    
    student = {
        'id': next_id,
        'name': data['name'],
        'grade': data['grade'],
        'section': data['section'],
        'contact': data['contact'],
        'date_registered': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    students.append(student)
    next_id += 1
    return jsonify({'message': 'Student added', 'id': student['id']}), 201

@app.route('/students', methods=['GET'])
def get_all_students():
    return jsonify(list(reversed(students)))

@app.route('/student/<int:id>', methods=['GET'])
def get_student(id):
    student = next((s for s in students if s['id'] == id), None)
    if student:
        return jsonify(student)
    return jsonify({'error': 'Not found'}), 404

@app.route('/student/<int:id>', methods=['PUT'])
def update_student(id):
    data = request.get_json()
    student = next((s for s in students if s['id'] == id), None)
    if not student:
        return jsonify({'error': 'Not found'}), 404
    student.update({
        'name': data.get('name', student['name']),
        'grade': data.get('grade', student['grade']),
        'section': data.get('section', student['section']),
        'contact': data.get('contact', student['contact'])
    })
    return jsonify({'message': 'Updated'})

@app.route('/student/<int:id>', methods=['DELETE'])
def delete_student(id):
    global students
    length_before = len(students)
    students = [s for s in students if s['id'] != id]
    if len(students) < length_before:
        return jsonify({'message': 'Deleted'})
    return jsonify({'error': 'Not found'}), 404

@app.route('/students/count')
def count_students():
    return jsonify({'count': len(students)})

@app.route('/students/export')
def export_students():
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
<!-- Keep your existing HTML template here -->
"""  

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
