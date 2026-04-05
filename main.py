from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
import re
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config['MESSAGE_CATEGORIES'] = ['success', 'info', 'warning', 'danger']

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'student_system'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)

app.secret_key = os.urandom(24)

@app.route('/')
def home():
    if 'loggedin' in session:
        if session['role'] == 'student':
            return redirect(url_for('student_dashboard'))
        elif session['role'] == 'professor':
            return redirect(url_for('professor_dashboard'))
        elif session['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form:
        username = request.form['username']
        password = request.form['password']
        
        cur = mysql.connection.cursor()
        
        cur.execute('SELECT * FROM users WHERE username = %s', (username,))
        user = cur.fetchone()
        
        if user and check_password_hash(user['password'], password):
            session['loggedin'] = True
            session['id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            
            if user['role'] == 'student':
                return redirect(url_for('student_dashboard'))
            elif user['role'] == 'professor':
                return redirect(url_for('professor_dashboard'))
            elif user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
        else:
            msg = 'Incorrect username/password!'
        
        cur.close()
    
    return render_template('login/login.html', msg=msg)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    msg = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form and 'email' in request.form and 'role' in request.form:
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        role = request.form['role']
        
        if role == 'admin':
            admin_code = request.form.get('admin_code', '')
            if admin_code != 'admin123':
                msg = 'Invalid admin security code!'
                return render_template('signup/signup.html', msg=msg)
        
        cur = mysql.connection.cursor()
        
        cur.execute('SELECT * FROM users WHERE username = %s', (username,))
        account = cur.fetchone()
        
        if account:
            msg = 'Account already exists!'
        elif not re.match(r'[^@]+@[^@]+\.[^@]+', email):
            msg = 'Invalid email address!'
        elif not re.match(r'[A-Za-z0-9]+', username):
            msg = 'Username must contain only characters and numbers!'
        elif not username or not password or not email:
            msg = 'Please fill out the form!'
        else:
            hashed_password = generate_password_hash(password)
            
            cur.execute('INSERT INTO users (username, password, email, role) VALUES (%s, %s, %s, %s)', 
                        (username, hashed_password, email, role))
            mysql.connection.commit()
            
            if role == 'student':
                cur.execute('INSERT INTO students (user_id, name, email) VALUES (%s, %s, %s)', 
                            (cur.lastrowid, username, email))
            elif role == 'professor':
                cur.execute('INSERT INTO professors (user_id, name, email) VALUES (%s, %s, %s)', 
                            (cur.lastrowid, username, email))
            
            mysql.connection.commit()
            msg = 'You have successfully registered!'
        cur.close()
    
    return render_template('signup/signup.html', msg=msg)

@app.route('/logout')
def logout():
    session.pop('loggedin', None)
    session.pop('id', None)
    session.pop('username', None)
    session.pop('role', None)
    return redirect(url_for('login'))

# ==========================================
# STUDENT ROUTES
# ==========================================

@app.route('/student/dashboard')
def student_dashboard():
    if 'loggedin' in session and session['role'] == 'student':
        cur = mysql.connection.cursor()
        
        cur.execute('SELECT * FROM students WHERE user_id = %s', (session['id'],))
        student = cur.fetchone()
        
        cur.execute('''
            SELECT s.*, p.name as professor_name 
            FROM subjects s 
            JOIN enrollments e ON s.id = e.subject_id 
            JOIN professors p ON s.professor_id = p.id
            WHERE e.student_id = %s
        ''', (student['id'],))
        subjects = cur.fetchall()
        
        cur.close()
        
        return render_template('dashboard/student/index.html', student=student, subjects=subjects)
    
    return redirect(url_for('login'))

@app.route('/student/info')
def student_info():
    if 'loggedin' in session and session['role'] == 'student':
        cur = mysql.connection.cursor()
        
        cur.execute('SELECT * FROM students WHERE user_id = %s', (session['id'],))
        student = cur.fetchone()
        
        cur.close()
        
        return render_template('dashboard/student/view_info.html', student=student)
    
    return redirect(url_for('login'))

@app.route('/student/subjects')
def student_subjects():
    if 'loggedin' in session and session['role'] == 'student':
        cur = mysql.connection.cursor()
        
        # 1. Get Student Details
        cur.execute('SELECT * FROM students WHERE user_id = %s', (session['id'],))
        student = cur.fetchone()
        
        if not student:
            flash('Student record not found.', 'danger')
            return redirect(url_for('dashboard'))

        # 2. Get Enrolled Subjects
        # We fetch basic subject info + professor info
        cur.execute('''
            SELECT s.id, s.name, s.code, s.description, s.credits, 
                   p.name as professor_name, p.email as professor_email
            FROM subjects s 
            JOIN enrollments e ON s.id = e.subject_id 
            JOIN professors p ON s.professor_id = p.id
            WHERE e.student_id = %s
        ''', (student['id'],))
        
        # store results in a temporary variable
        subjects_results = cur.fetchall()
        
        # 3. Process Subjects and Fetch Activities for each
        subjects_list = []
        
        for sub in subjects_results:
            # Convert the row to a standard python dictionary to make it mutable
            # This ensures we can add the 'activities' key to it without errors
            subject_obj = dict(sub)
            
            # Fetch activities specific to this subject ID
            # Assuming you have a table named 'activities'
            cur.execute('''
                SELECT id, title, description, type, deadline, max_score 
                FROM activities 
                WHERE subject_id = %s 
                ORDER BY deadline ASC
            ''', (subject_obj['id'],))
            
            activities = cur.fetchall()
            
            # Inject the activities list into the subject dictionary
            subject_obj['activities'] = activities
            
            # Add the complete object to our final list
            subjects_list.append(subject_obj)
        
        cur.close()
        
        # Pass the processed list (subjects_list) to the template
        return render_template('dashboard/student/subjects.html', student=student, subjects=subjects_list)
    
    return redirect(url_for('login'))

@app.route('/student/update_profile', methods=['POST'])
def update_student_profile():
    if 'loggedin' in session and session['role'] == 'student':
        if request.method == 'POST':
            name = request.form['name']
            email = request.form['email']
            phone = request.form['phone']
            address = request.form['address']
            dob = request.form['dob'] if request.form['dob'] else None
            
            cur = mysql.connection.cursor()
            
            cur.execute('SELECT * FROM students WHERE user_id = %s', (session['id'],))
            student = cur.fetchone()
            
            cur.execute('''
                UPDATE students 
                SET name = %s, email = %s, phone = %s, address = %s, date_of_birth = %s 
                WHERE user_id = %s
            ''', (name, email, phone, address, dob, session['id']))
            
            cur.execute('UPDATE users SET email = %s WHERE id = %s', (email, session['id']))
            
            mysql.connection.commit()
            cur.close()
            
            flash('Profile updated successfully!', 'success')
        
        return redirect(url_for('student_info'))
    
    return redirect(url_for('login'))

@app.route('/student/enroll', methods=['GET', 'POST'])
def student_enroll():
    if 'loggedin' in session and session['role'] == 'student':
        cur = mysql.connection.cursor()
        
        cur.execute('SELECT * FROM students WHERE user_id = %s', (session['id'],))
        student = cur.fetchone()
        
        cur.execute('''
            SELECT s.*, p.name as professor_name 
            FROM subjects s
            JOIN professors p ON s.professor_id = p.id
            WHERE s.id NOT IN (
                SELECT subject_id FROM enrollments WHERE student_id = %s
            )
        ''', (student['id'],))
        available_subjects = cur.fetchall()
        
        if request.method == 'POST' and 'subject_code' in request.form:
            subject_code = request.form['subject_code']
            
            cur.execute('SELECT * FROM subjects WHERE code = %s', (subject_code,))
            subject = cur.fetchone()
            
            if subject:
                cur.execute('SELECT * FROM enrollments WHERE student_id = %s AND subject_id = %s', 
                            (student['id'], subject['id']))
                enrollment = cur.fetchone()
                
                if enrollment:
                    flash('You are already enrolled in this subject!', 'warning')
                else:
                    cur.execute('INSERT INTO enrollments (student_id, subject_id, enrollment_date) VALUES (%s, %s, CURDATE())', 
                                (student['id'], subject['id']))
                    mysql.connection.commit()
                    flash(f'Successfully enrolled in {subject["name"]}!', 'success')
                    
                    return redirect(url_for('student_enroll'))
            else:
                flash('Invalid subject code. Please try again.', 'danger')
        
        cur.close()
        
        return render_template('dashboard/student/enroll.html', 
                              student=student, 
                              available_subjects=available_subjects)
    
    return redirect(url_for('login'))

@app.route('/student/drop_subject', methods=['POST'])
def drop_subject():
    if 'loggedin' in session and session['role'] == 'student':
        if request.method == 'POST' and 'subject_id' in request.form:
            subject_id = request.form['subject_id']
            
            cur = mysql.connection.cursor()
            
            cur.execute('SELECT * FROM students WHERE user_id = %s', (session['id'],))
            student = cur.fetchone()
            
            cur.execute('SELECT * FROM subjects WHERE id = %s', (subject_id,))
            subject = cur.fetchone()
            
            if subject:
                cur.execute('DELETE FROM enrollments WHERE student_id = %s AND subject_id = %s', 
                            (student['id'], subject_id))
                mysql.connection.commit()
                
                if cur.rowcount > 0:
                    flash(f'Successfully dropped {subject["name"]}!', 'success')
                else:
                    flash('You are not enrolled in this subject!', 'warning')
            else:
                flash('Subject not found!', 'danger')
            
            cur.close()
        
        return redirect(request.referrer or url_for('student_subjects'))
    
    return redirect(url_for('login'))

# ==========================================
# PROFESSOR ROUTES
# ==========================================

@app.route('/professor/dashboard')
def professor_dashboard():
    if 'loggedin' in session and session['role'] == 'professor':
        cur = mysql.connection.cursor()
        
        cur.execute('SELECT * FROM professors WHERE user_id = %s', (session['id'],))
        professor = cur.fetchone()
        
        cur.execute('SELECT * FROM subjects WHERE professor_id = %s', (professor['id'],))
        subjects = cur.fetchall()
        
        cur.execute('''
            SELECT COUNT(DISTINCT e.student_id) as total_students
            FROM subjects s
            JOIN enrollments e ON s.id = e.subject_id
            WHERE s.professor_id = %s
        ''', (professor['id'],))
        total_students = cur.fetchone()['total_students']
        
        cur.close()
        
        return render_template('dashboard/professor/index.html', 
                              professor=professor, 
                              subjects=subjects, 
                              total_students=total_students)
    
    return redirect(url_for('login'))

@app.route('/professor/info')
def professor_info():
    if 'loggedin' in session and session['role'] == 'professor':
        cur = mysql.connection.cursor()
        
        cur.execute('SELECT * FROM professors WHERE user_id = %s', (session['id'],))
        professor = cur.fetchone()
        
        cur.close()
        
        return render_template('dashboard/professor/prof_info.html', professor=professor)
    
    return redirect(url_for('login'))

@app.route('/professor/subjects')
def professor_subjects():
    if 'loggedin' in session and session['role'] == 'professor':
        cur = mysql.connection.cursor()
        
        cur.execute('SELECT * FROM professors WHERE user_id = %s', (session['id'],))
        professor = cur.fetchone()
        
        # Fetch subjects and enroll count
        cur.execute('''
            SELECT s.*, COUNT(e.student_id) as enrolled_count
            FROM subjects s
            LEFT JOIN enrollments e ON s.id = e.subject_id
            WHERE s.professor_id = %s
            GROUP BY s.id
        ''', (professor['id'],))
        subjects = cur.fetchall()
        
        subjects_with_details = []
        for subject in subjects:
            # 1. Fetch Enrolled Students
            cur.execute('''
                SELECT st.*
                FROM students st
                JOIN enrollments e ON st.id = e.student_id
                WHERE e.subject_id = %s
            ''', (subject['id'],))
            students = cur.fetchall()
            subject['students'] = students
            
            # 2. Fetch Activities (NEW)
            cur.execute('''
                SELECT * FROM activities 
                WHERE subject_id = %s 
                ORDER BY created_at DESC
            ''', (subject['id'],))
            activities = cur.fetchall()
            subject['activities'] = activities

            subjects_with_details.append(subject)
        
        cur.close()
        
        return render_template('dashboard/professor/subjects.html', 
                              professor=professor, 
                              subjects=subjects_with_details)
    
    return redirect(url_for('login'))

@app.route('/professor/update_profile', methods=['POST'])
def update_professor_profile():
    if 'loggedin' in session and session['role'] == 'professor':
        if request.method == 'POST':
            name = request.form['name']
            email = request.form['email']
            phone = request.form['phone']
            department = request.form['department']
            qualification = request.form['qualification']
            
            cur = mysql.connection.cursor()
            
            cur.execute('''
                UPDATE professors 
                SET name = %s, email = %s, phone = %s, department = %s, qualification = %s 
                WHERE user_id = %s
            ''', (name, email, phone, department, qualification, session['id']))
            
            cur.execute('UPDATE users SET email = %s WHERE id = %s', (email, session['id']))
            
            mysql.connection.commit()
            cur.close()
            
            flash('Profile updated successfully!', 'success')
        
        return redirect(url_for('professor_info'))
    
    return redirect(url_for('login'))

# --- SUBJECT MANAGEMENT ---

@app.route('/professor/add_subject', methods=['POST'])
def add_subject():
    if 'loggedin' in session and session['role'] == 'professor':
        if request.method == 'POST':
            name = request.form['name']
            code = request.form['code']
            description = request.form['description']
            credits = request.form['credits']
            
            cur = mysql.connection.cursor()
            
            cur.execute('SELECT * FROM professors WHERE user_id = %s', (session['id'],))
            professor = cur.fetchone()
            
            cur.execute('SELECT * FROM subjects WHERE code = %s', (code,))
            existing_subject = cur.fetchone()
            
            if existing_subject:
                flash('Subject code already exists!', 'danger')
            else:
                cur.execute('''
                    INSERT INTO subjects (name, code, description, credits, professor_id) 
                    VALUES (%s, %s, %s, %s, %s)
                ''', (name, code, description, credits, professor['id']))
                
                mysql.connection.commit()
                flash('Subject added successfully!', 'success')
            
            cur.close()
        
        return redirect(url_for('professor_subjects'))
    
    return redirect(url_for('login'))

@app.route('/professor/update_subject', methods=['POST'])
def update_subject():
    if 'loggedin' in session and session['role'] == 'professor':
        if request.method == 'POST':
            subject_id = request.form['subject_id']
            name = request.form['name']
            code = request.form['code']
            description = request.form['description']
            credits = request.form['credits']
            
            cur = mysql.connection.cursor()
            
            cur.execute('SELECT * FROM professors WHERE user_id = %s', (session['id'],))
            professor = cur.fetchone()
            
            cur.execute('SELECT * FROM subjects WHERE id = %s AND professor_id = %s', (subject_id, professor['id']))
            subject = cur.fetchone()
            
            if subject:
                cur.execute('SELECT * FROM subjects WHERE code = %s AND id != %s', (code, subject_id))
                existing_subject = cur.fetchone()
                
                if existing_subject:
                    flash('Subject code already exists!', 'danger')
                else:
                    cur.execute('''
                        UPDATE subjects 
                        SET name = %s, code = %s, description = %s, credits = %s 
                        WHERE id = %s
                    ''', (name, code, description, credits, subject_id))
                    
                    mysql.connection.commit()
                    flash('Subject updated successfully!', 'success')
            else:
                flash('You do not have permission to update this subject!', 'danger')
            
            cur.close()
        
        return redirect(url_for('professor_subjects'))
    
    return redirect(url_for('login'))

@app.route('/professor/delete_subject', methods=['POST'])
def delete_subject():
    if 'loggedin' in session and session['role'] == 'professor':
        if request.method == 'POST':
            subject_id = request.form['subject_id']
            
            cur = mysql.connection.cursor()
            
            cur.execute('SELECT * FROM professors WHERE user_id = %s', (session['id'],))
            professor = cur.fetchone()
            
            cur.execute('SELECT * FROM subjects WHERE id = %s AND professor_id = %s', (subject_id, professor['id']))
            subject = cur.fetchone()
            
            if subject:
                cur.execute('DELETE FROM enrollments WHERE subject_id = %s', (subject_id,))
                
                # Also delete activities associated with subject
                cur.execute('DELETE FROM activities WHERE subject_id = %s', (subject_id,))

                cur.execute('DELETE FROM subjects WHERE id = %s', (subject_id,))
                
                mysql.connection.commit()
                flash('Subject deleted successfully!', 'success')
            else:
                flash('You do not have permission to delete this subject!', 'danger')
            
            cur.close()
        
        return redirect(url_for('professor_subjects'))
    
    return redirect(url_for('login'))

# --- ACTIVITY MANAGEMENT (NEW) ---

@app.route('/professor/add_activity', methods=['POST'])
def add_activity():
    if 'loggedin' in session and session['role'] == 'professor':
        if request.method == 'POST':
            subject_id = request.form['subject_id']
            title = request.form['title']
            activity_type = request.form['type']
            max_score = request.form['max_score']
            deadline = request.form['deadline']
            description = request.form['description']
            
            # Handle empty deadline
            if not deadline:
                deadline = None

            cur = mysql.connection.cursor()
            
            # Verify ownership
            cur.execute('SELECT * FROM professors WHERE user_id = %s', (session['id'],))
            professor = cur.fetchone()
            
            cur.execute('SELECT * FROM subjects WHERE id = %s AND professor_id = %s', (subject_id, professor['id']))
            subject = cur.fetchone()
            
            if subject:
                cur.execute('''
                    INSERT INTO activities (subject_id, title, type, max_score, deadline, description) 
                    VALUES (%s, %s, %s, %s, %s, %s)
                ''', (subject_id, title, activity_type, max_score, deadline, description))
                
                mysql.connection.commit()
                flash('Activity created successfully!', 'success')
            else:
                flash('Unauthorized action or Subject not found.', 'danger')
            
            cur.close()
        
        return redirect(url_for('professor_subjects'))
    return redirect(url_for('login'))

@app.route('/professor/delete_activity', methods=['POST'])
def delete_activity():
    if 'loggedin' in session and session['role'] == 'professor':
        if request.method == 'POST':
            activity_id = request.form['activity_id']
            
            cur = mysql.connection.cursor()
            
            # Verify that the activity belongs to a subject owned by this professor
            cur.execute('SELECT * FROM professors WHERE user_id = %s', (session['id'],))
            professor = cur.fetchone()
            
            cur.execute('''
                SELECT a.* FROM activities a
                JOIN subjects s ON a.subject_id = s.id
                WHERE a.id = %s AND s.professor_id = %s
            ''', (activity_id, professor['id']))
            
            activity = cur.fetchone()
            
            if activity:
                cur.execute('DELETE FROM activities WHERE id = %s', (activity_id,))
                mysql.connection.commit()
                flash('Activity deleted successfully!', 'success')
            else:
                flash('Activity not found or Unauthorized.', 'danger')
            
            cur.close()
            
        return redirect(url_for('professor_subjects'))
    return redirect(url_for('login'))

# ==========================================
# ADMIN ROUTES
# ==========================================

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'loggedin' in session and session['role'] == 'admin':
        cur = mysql.connection.cursor()
        
        cur.execute('SELECT COUNT(*) as count FROM students')
        student_count = cur.fetchone()['count']
        
        cur.execute('SELECT COUNT(*) as count FROM professors')
        professor_count = cur.fetchone()['count']
        
        cur.execute('SELECT COUNT(*) as count FROM subjects')
        subject_count = cur.fetchone()['count']
        
        cur.close()
        
        return render_template('dashboard/admin/index.html', 
                              student_count=student_count,
                              professor_count=professor_count,
                              subject_count=subject_count)
    
    return redirect(url_for('login'))

@app.route('/admin/manage_students', methods=['GET', 'POST'])
def manage_students():
    if 'loggedin' in session and session['role'] == 'admin':
        cur = mysql.connection.cursor()
        
        if request.method == 'POST':
            if 'add_student' in request.form:
                name = request.form['name']
                email = request.form['email']
                
                username = email.split('@')[0]
                password = generate_password_hash('password123')
                
                cur.execute('INSERT INTO users (username, password, email, role) VALUES (%s, %s, %s, %s)', 
                            (username, password, email, 'student'))
                mysql.connection.commit()
                
                cur.execute('INSERT INTO students (user_id, name, email) VALUES (%s, %s, %s)', 
                            (cur.lastrowid, name, email))
                mysql.connection.commit()
                
                flash('Student added successfully!', 'success')
            
            elif 'edit_student' in request.form:
                student_id = request.form['student_id']
                name = request.form['name']
                email = request.form['email']
                
                cur.execute('UPDATE students SET name = %s, email = %s WHERE id = %s', 
                            (name, email, student_id))
                mysql.connection.commit()
                
                flash('Student updated successfully!', 'success')
            
            elif 'delete_student' in request.form:
                student_id = request.form['student_id']
                
                cur.execute('SELECT user_id FROM students WHERE id = %s', (student_id,))
                user_id = cur.fetchone()['user_id']
                
                cur.execute('DELETE FROM enrollments WHERE student_id = %s', (student_id,))
                
                cur.execute('DELETE FROM students WHERE id = %s', (student_id,))
                
                cur.execute('DELETE FROM users WHERE id = %s', (user_id,))
                
                mysql.connection.commit()
                
                flash('Student deleted successfully!', 'success')
        
        cur.execute('SELECT * FROM students')
        students = cur.fetchall()
        
        cur.close()
        
        return render_template('dashboard/admin/manage_students.html', students=students)
    
    return redirect(url_for('login'))

@app.route('/admin/manage_professors', methods=['GET', 'POST'])
def manage_professors():
    if 'loggedin' in session and session['role'] == 'admin':
        cur = mysql.connection.cursor()
        
        if request.method == 'POST':
            if 'add_professor' in request.form:
                name = request.form['name']
                email = request.form['email']
                department = request.form.get('department', '')
                qualification = request.form.get('qualification', '')
                
                username = email.split('@')[0]
                password = generate_password_hash('password123')
                
                cur.execute('INSERT INTO users (username, password, email, role) VALUES (%s, %s, %s, %s)', 
                            (username, password, email, 'professor'))
                mysql.connection.commit()
                
                cur.execute('INSERT INTO professors (user_id, name, email, department, qualification) VALUES (%s, %s, %s, %s, %s)', 
                            (cur.lastrowid, name, email, department, qualification))
                mysql.connection.commit()
                
                flash('Professor added successfully!', 'success')
            
            elif 'edit_professor' in request.form:
                professor_id = request.form['professor_id']
                name = request.form['name']
                email = request.form['email']
                department = request.form.get('department', '')
                qualification = request.form.get('qualification', '')
                
                cur.execute('UPDATE professors SET name = %s, email = %s, department = %s, qualification = %s WHERE id = %s', 
                            (name, email, department, qualification, professor_id))
                
                cur.execute('SELECT user_id FROM professors WHERE id = %s', (professor_id,))
                user_id = cur.fetchone()['user_id']
                
                cur.execute('UPDATE users SET email = %s WHERE id = %s', (email, user_id))
                
                mysql.connection.commit()
                flash('Professor updated successfully!', 'success')
            
            elif 'delete_professor' in request.form:
                professor_id = request.form['professor_id']
                
                cur.execute('SELECT user_id FROM professors WHERE id = %s', (professor_id,))
                user_id = cur.fetchone()['user_id']
                
                cur.execute('SELECT COUNT(*) as count FROM subjects WHERE professor_id = %s', (professor_id,))
                subject_count = cur.fetchone()['count']
                
                if subject_count > 0:
                    flash('Cannot delete professor with assigned subjects. Please reassign subjects first.', 'danger')
                else:
                    cur.execute('DELETE FROM professors WHERE id = %s', (professor_id,))
                    
                    cur.execute('DELETE FROM users WHERE id = %s', (user_id,))
                    
                    mysql.connection.commit()
                    flash('Professor deleted successfully!', 'success')
        
        cur.execute('SELECT * FROM professors')
        professors = cur.fetchall()
        
        cur.close()
        
        return render_template('dashboard/admin/manage_professors.html', professors=professors)
    
    return redirect(url_for('login'))

@app.route('/admin/manage_subjects', methods=['GET', 'POST'])
def manage_subjects():
    if 'loggedin' in session and session['role'] == 'admin':
        cur = mysql.connection.cursor()
        
        if request.method == 'POST':
            if 'add_subject' in request.form:
                name = request.form['name']
                code = request.form['code']
                description = request.form.get('description', '')
                credits = request.form['credits']
                
                professor_id = request.form.get('professor_id')
                if not professor_id or professor_id == '':
                    professor_id = None
                
                cur.execute('SELECT * FROM subjects WHERE code = %s', (code,))
                existing_subject = cur.fetchone()
                
                if existing_subject:
                    flash('Subject code already exists!', 'danger')
                else:
                    cur.execute('''
                        INSERT INTO subjects (name, code, description, credits, professor_id) 
                        VALUES (%s, %s, %s, %s, %s)
                    ''', (name, code, description, credits, professor_id))
                    
                    mysql.connection.commit()
                    flash('Subject added successfully!', 'success')
            
            elif 'edit_subject' in request.form:
                subject_id = request.form['subject_id']
                name = request.form['name']
                code = request.form['code']
                description = request.form.get('description', '')
                credits = request.form['credits']
                
                professor_id = request.form.get('professor_id')
                if not professor_id or professor_id == '':
                    professor_id = None
                
                cur.execute('SELECT * FROM subjects WHERE code = %s AND id != %s', (code, subject_id))
                existing_subject = cur.fetchone()
                
                if existing_subject:
                    flash('Subject code already exists!', 'danger')
                else:
                    cur.execute('''
                        UPDATE subjects 
                        SET name = %s, code = %s, description = %s, credits = %s, professor_id = %s 
                        WHERE id = %s
                    ''', (name, code, description, credits, professor_id, subject_id))
                    
                    mysql.connection.commit()
                    flash('Subject updated successfully!', 'success')
            
            elif 'delete_subject' in request.form:
                subject_id = request.form['subject_id']
                
                cur.execute('SELECT COUNT(*) as count FROM enrollments WHERE subject_id = %s', (subject_id,))
                result = cur.fetchone()
                enrollment_count = result['count'] if result else 0
                
                if enrollment_count > 0:
                    flash('Cannot delete subject with enrolled students. Please remove enrollments first.', 'danger')
                else:
                    cur.execute('DELETE FROM activities WHERE subject_id = %s', (subject_id,))
                    cur.execute('DELETE FROM subjects WHERE id = %s', (subject_id,))
                    mysql.connection.commit()
                    flash('Subject deleted successfully!', 'success')
            
            return redirect(url_for('manage_subjects'))

        cur.execute('''
            SELECT s.*, p.name as professor_name 
            FROM subjects s
            LEFT JOIN professors p ON s.professor_id = p.id
        ''')
        subjects = cur.fetchall()
        
        if subjects:
            for subject in subjects:
                cur.execute('''
                    SELECT st.id, st.name, st.email
                    FROM students st
                    JOIN enrollments e ON st.id = e.student_id
                    WHERE e.subject_id = %s
                ''', (subject['id'],))
                subject['students'] = cur.fetchall()

        cur.execute('SELECT id, name FROM professors ORDER BY name')
        professors = cur.fetchall()
        
        cur.close()
        
        return render_template('dashboard/admin/manage_subjects.html', 
                              subjects=subjects,
                              professors=professors)
    
    return redirect(url_for('login'))
@app.route('/submit_activity', methods=['POST'])
def submit_activity():
    if 'activity_id' not in request.form:
        flash('Invalid activity submission.', 'danger')
        return redirect(url_for('student_subjects'))

    activity_id = request.form.get('activity_id')
    text_answer = request.form.get('text_answer', '').strip()
    uploaded_file = request.files.get('file_upload')

    file_path = None
    if uploaded_file and uploaded_file.filename != '':
        # Securely save the file (You'll need a utility for this)
        # file_path = save_uploaded_file(uploaded_file)
        file_path = "path/to/saved/file.pdf" # Placeholder

    if not text_answer and not file_path:
        flash('Please provide either a text answer or a file to submit.', 'warning')
        return redirect(url_for('student_subjects'))

    # Logic to save the submission in the database linked to the student and activity_id
    # save_submission_to_db(student_id, activity_id, text_answer, file_path)

    flash(f'Activity "{activity_id}" submitted successfully!', 'success')
    return redirect(url_for('student_subjects'))
if __name__ == '__main__':
    app.run(debug=True)