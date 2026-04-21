import os
import sqlite3
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, session, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
basedir = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(basedir, 'school.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + DB_PATH
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = "school_secret_key_2025"
db = SQLAlchemy(app)

# ──────────────────────────────────────────────────────────
#  MODELS
# ──────────────────────────────────────────────────────────

class User(db.Model):
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role     = db.Column(db.String(20), nullable=False)  # admin / teacher / parent
    roll_no  = db.Column(db.String(20), default='')      # linked student roll_no (for parents)

class Student(db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(100), nullable=False)
    roll_no       = db.Column(db.String(20), unique=True, nullable=False)
    student_class = db.Column(db.String(20))
    phone         = db.Column(db.String(20))
    address       = db.Column(db.String(200))

class Result(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    roll_no      = db.Column(db.String(20), nullable=False)
    result_class = db.Column(db.String(20))
    exam_term    = db.Column(db.String(50))
    english      = db.Column(db.Integer, default=0)
    maths        = db.Column(db.Integer, default=0)
    urdu         = db.Column(db.Integer, default=0)
    science      = db.Column(db.Integer, default=0)
    islamiat     = db.Column(db.Integer, default=0)
    computer     = db.Column(db.Integer, default=0)
    physics      = db.Column(db.Integer, default=0)
    chemistry    = db.Column(db.Integer, default=0)
    sst          = db.Column(db.Integer, default=0)   # Social Studies
    sindhi       = db.Column(db.Integer, default=0)   # Optional
    drawing      = db.Column(db.Integer, default=0)   # Optional
    pak_studies  = db.Column(db.Integer, default=0)   # Pakistan Studies
    phy_lab      = db.Column(db.Integer, default=0)
    chem_lab     = db.Column(db.Integer, default=0)
    bio_lab      = db.Column(db.Integer, default=0)
    comp_lab     = db.Column(db.Integer, default=0)

class Complaint(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    feedback     = db.Column(db.Text, nullable=False)
    date         = db.Column(db.String(50), default='')
    status       = db.Column(db.String(20), default='Pending')
    submitted_by = db.Column(db.String(50), default='')   # username of submitter

class PTM(db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    date        = db.Column(db.String(50))
    time        = db.Column(db.String(50))
    parent_info = db.Column(db.String(100))

class PTMResponse(db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    ptm_id      = db.Column(db.Integer, nullable=False)
    parent_user = db.Column(db.String(50), nullable=False)
    status      = db.Column(db.String(20), default='Pending')  # Accepted / Declined
    excuse      = db.Column(db.Text, default='')
    responded   = db.Column(db.String(50), default='')

class Attendance(db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    roll_no       = db.Column(db.String(20), nullable=False)
    student_name  = db.Column(db.String(100))
    student_class = db.Column(db.String(20))
    date          = db.Column(db.String(20), nullable=False)
    status        = db.Column(db.String(10), nullable=False)

class Discipline(db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    roll_no       = db.Column(db.String(20), nullable=False)
    student_name  = db.Column(db.String(100))
    student_class = db.Column(db.String(20))
    month         = db.Column(db.String(20), nullable=False)
    score         = db.Column(db.Integer, default=0)

class Fee(db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    roll_no       = db.Column(db.String(20), nullable=False)
    student_name  = db.Column(db.String(100))
    student_class = db.Column(db.String(20))
    month         = db.Column(db.String(20), nullable=False)
    amount        = db.Column(db.Integer, default=0)
    status        = db.Column(db.String(20), default='Unpaid')
    paid_date     = db.Column(db.String(50), default='')

class Announcement(db.Model):
    id       = db.Column(db.Integer, primary_key=True)
    title    = db.Column(db.String(200), nullable=False)
    message  = db.Column(db.Text, nullable=False)
    date     = db.Column(db.String(50), default='')
    category = db.Column(db.String(50), default='General')

class Homework(db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    subject       = db.Column(db.String(100), nullable=False)
    description   = db.Column(db.Text, nullable=False)
    student_class = db.Column(db.String(20))
    due_date      = db.Column(db.String(50))
    assigned_date = db.Column(db.String(50), default='')
    status        = db.Column(db.String(20), default='Pending')

class Timetable(db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    student_class = db.Column(db.String(20), nullable=False)
    day           = db.Column(db.String(20), nullable=False)
    period        = db.Column(db.String(10), nullable=False)
    subject       = db.Column(db.String(100), nullable=False)
    teacher       = db.Column(db.String(100), default='')
    time_slot     = db.Column(db.String(50), default='')

# ──────────────────────────────────────────────────────────
#  DB MIGRATION — safely add missing columns to old DB
# ──────────────────────────────────────────────────────────

def migrate_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # complaint table: add date & status if missing
    c.execute("PRAGMA table_info(complaint)")
    complaint_cols = [row[1] for row in c.fetchall()]
    if 'date' not in complaint_cols:
        c.execute("ALTER TABLE complaint ADD COLUMN date TEXT DEFAULT ''")
    if 'status' not in complaint_cols:
        c.execute("ALTER TABLE complaint ADD COLUMN status TEXT DEFAULT 'Pending'")

    # user table: add roll_no column if missing
    c.execute("PRAGMA table_info(user)")
    user_cols = [row[1] for row in c.fetchall()]
    if 'roll_no' not in user_cols:
        c.execute("ALTER TABLE user ADD COLUMN roll_no TEXT DEFAULT ''")

    # complaint: add submitted_by column if missing
    c.execute("PRAGMA table_info(complaint)")
    comp_cols2 = [row[1] for row in c.fetchall()]
    if 'submitted_by' not in comp_cols2:
        c.execute("ALTER TABLE complaint ADD COLUMN submitted_by TEXT DEFAULT ''")

    # result table: add new subject columns if missing
    c.execute("PRAGMA table_info(result)")
    result_cols = [row[1] for row in c.fetchall()]
    for col in ['sst', 'sindhi', 'drawing', 'pak_studies']:
        if col not in result_cols:
            c.execute(f"ALTER TABLE result ADD COLUMN {col} INTEGER DEFAULT 0")

    conn.commit()
    conn.close()

# ──────────────────────────────────────────────────────────
#  HELPER
# ──────────────────────────────────────────────────────────

def calc_result(result):
    # All possible theory subjects — each counts 100 marks ONLY if > 0
    all_subjects = [
        result.english, result.maths, result.urdu, result.science,
        result.islamiat, result.computer, result.physics, result.chemistry,
        result.sst, result.sindhi, result.drawing, result.pak_studies
    ]
    # Count only subjects that were actually entered (> 0)
    filled = [m for m in all_subjects if m > 0]
    total  = sum(filled)
    max_m  = len(filled) * 100   # e.g. 6 subjects = 600, 8 = 800

    # Add labs for class 9 & 10
    if result.result_class in ['9', '10']:
        labs = [m for m in [result.phy_lab, result.chem_lab,
                             result.bio_lab, result.comp_lab] if m > 0]
        total += sum(labs)
        max_m += len(labs) * 100

    pct = round((total / max_m) * 100, 1) if max_m > 0 else 0
    if pct >= 80:   grade = 'A'
    elif pct >= 65: grade = 'B'
    elif pct >= 50: grade = 'C'
    else:           grade = 'F'
    return total, max_m, pct, grade, pct >= 50

def logged_in():
    return 'user_id' in session

def is_admin():
    return session.get('role') == 'admin'

def is_staff():
    return session.get('role') in ['admin', 'teacher']

# ──────────────────────────────────────────────────────────
#  AUTH
# ──────────────────────────────────────────────────────────

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if logged_in():
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('dashboard'))
        flash('Incorrect username or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# ──────────────────────────────────────────────────────────
#  DASHBOARD
# ──────────────────────────────────────────────────────────

@app.route('/dashboard')
def dashboard():
    if not logged_in():
        return redirect(url_for('login'))

    today_str    = date.today().strftime('%Y-%m-%d')
    role         = session.get('role')
    current_user = session.get('username')

    # ── If parent: get their linked roll_no and filter everything ──
    my_roll_no  = None
    my_student  = None
    if role == 'parent':
        parent_acc = User.query.filter_by(username=current_user, role='parent').first()
        if parent_acc and parent_acc.roll_no:
            my_roll_no = parent_acc.roll_no
            my_student = Student.query.filter_by(roll_no=my_roll_no).first()

    # ── Queries: parents only see their child's data ──
    if role == 'parent' and my_roll_no:
        students      = [my_student] if my_student else []
        attendance    = Attendance.query.filter_by(roll_no=my_roll_no).order_by(Attendance.date.desc()).all()
        discipline    = Discipline.query.filter_by(roll_no=my_roll_no).order_by(Discipline.month.desc()).all()
        fees          = Fee.query.filter_by(roll_no=my_roll_no).order_by(Fee.id.desc()).all()
        results       = Result.query.filter_by(roll_no=my_roll_no).order_by(Result.id.desc()).all()
        # homework filtered by child's class
        child_class   = my_student.student_class if my_student else ''
        homework      = Homework.query.filter_by(student_class=child_class).order_by(Homework.id.desc()).all()
        timetable     = Timetable.query.filter_by(student_class=child_class).all()
        # complaints: only this parent's own complaints
        complaints    = Complaint.query.filter_by(submitted_by=current_user).order_by(Complaint.id.desc()).all()
    else:
        students      = Student.query.order_by(Student.name).all()
        attendance    = Attendance.query.order_by(Attendance.date.desc()).all()
        discipline    = Discipline.query.order_by(Discipline.month.desc()).all()
        fees          = Fee.query.order_by(Fee.id.desc()).all()
        results       = Result.query.order_by(Result.id.desc()).all()
        homework      = Homework.query.order_by(Homework.id.desc()).all()
        timetable     = Timetable.query.all()
        complaints    = Complaint.query.order_by(Complaint.id.desc()).all()

    # ── These are always global ──
    meetings      = PTM.query.order_by(PTM.id.desc()).all()
    ptm_responses = PTMResponse.query.all()
    teachers      = User.query.filter_by(role='teacher').order_by(User.username).all()
    parent_users  = User.query.filter_by(role='parent').order_by(User.username).all()
    announcements = Announcement.query.order_by(Announcement.id.desc()).all()

    # ── Stats ──
    total_students = len(Student.query.all())
    present_today  = Attendance.query.filter_by(date=today_str, status='Present').count()
    unpaid_fees    = Fee.query.filter_by(status='Unpaid').count() if role != 'parent' else Fee.query.filter_by(roll_no=my_roll_no, status='Unpaid').count()
    pending_comp   = Complaint.query.filter_by(status='Pending').count()

    days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    classes    = sorted(set(t.student_class for t in timetable))

    return render_template('dashboard.html',
        role=role, students=students, complaints=complaints,
        meetings=meetings, attendance=attendance, discipline=discipline,
        fees=fees, announcements=announcements, homework=homework,
        timetable=timetable, results=results, classes=classes,
        total_students=total_students, present_today=present_today,
        unpaid_fees=unpaid_fees, pending_comp=pending_comp,
        today=today_str, days_order=days_order,
        teachers=teachers, ptm_responses=ptm_responses,
        parent_users=parent_users, my_student=my_student,
        current_user=current_user)

# ──────────────────────────────────────────────────────────
#  STUDENTS
# ──────────────────────────────────────────────────────────

@app.route('/add_student', methods=['POST'])
def add_student():
    if not is_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))
    roll = request.form.get('roll_no', '').strip()
    name = request.form.get('name', '').strip()
    if Student.query.filter_by(roll_no=roll).first():
        flash(f'Roll No {roll} already exists.', 'error')
    else:
        # Add student record
        db.session.add(Student(
            name=name,
            roll_no=roll,
            student_class=request.form.get('student_class', ''),
            phone=request.form.get('phone', '').strip(),
            address=request.form.get('address', '').strip()
        ))
        # Auto-create parent login account
        # Username: parent_<roll_no>   Password: parent<roll_no>
        parent_username = f'parent_{roll}'
        parent_password = f'parent{roll}'
        if not User.query.filter_by(username=parent_username).first():
            db.session.add(User(
                username=parent_username,
                password=generate_password_hash(parent_password),
                role='parent',
                roll_no=roll
            ))
        db.session.commit()
        flash(f'Student "{name}" added! Parent login → Username: parent_{roll} | Password: parent{roll}', 'success')
    return redirect(url_for('dashboard') + '#tab-students')

@app.route('/delete_student/<int:sid>')
def delete_student(sid):
    if not is_admin():
        return redirect(url_for('login'))
    s = Student.query.get_or_404(sid)
    # Also delete the linked parent account
    parent_user = User.query.filter_by(roll_no=s.roll_no, role='parent').first()
    if parent_user:
        db.session.delete(parent_user)
    db.session.delete(s)
    db.session.commit()
    flash(f'Student "{s.name}" and their parent account deleted.', 'success')
    return redirect(url_for('dashboard') + '#tab-students')

@app.route('/student/<roll_no>')
def student_profile(roll_no):
    if not logged_in():
        return redirect(url_for('login'))
    student    = Student.query.filter_by(roll_no=roll_no).first_or_404()
    results    = Result.query.filter_by(roll_no=roll_no).all()
    attendance = Attendance.query.filter_by(roll_no=roll_no).order_by(Attendance.date.desc()).all()
    discipline = Discipline.query.filter_by(roll_no=roll_no).all()
    fees       = Fee.query.filter_by(roll_no=roll_no).all()
    homework   = Homework.query.filter_by(student_class=student.student_class).order_by(Homework.id.desc()).all()

    present_count = sum(1 for a in attendance if a.status == 'Present')
    absent_count  = len(attendance) - present_count
    att_pct = round((present_count / len(attendance)) * 100) if attendance else 0

    results_data = []
    for r in results:
        t, m, p, g, passed = calc_result(r)
        results_data.append({'result': r, 'total': t, 'max': m, 'pct': p, 'grade': g, 'passed': passed})

    return render_template('student_profile.html',
        student=student, results_data=results_data,
        attendance=attendance, discipline=discipline,
        fees=fees, homework=homework,
        present_count=present_count, absent_count=absent_count,
        att_pct=att_pct, role=session.get('role'))

# ──────────────────────────────────────────────────────────
#  RESULTS
# ──────────────────────────────────────────────────────────

@app.route('/submit_result', methods=['POST'])
def submit_result():
    if not is_staff():
        return redirect(url_for('login'))
    def to_int(key):
        try: return max(0, min(100, int(request.form.get(key) or 0)))
        except: return 0
    r = Result(
        roll_no=request.form.get('roll_no'),
        result_class=request.form.get('result_class'),
        exam_term=request.form.get('exam_term'),
        english=to_int('english'),   maths=to_int('maths'),
        urdu=to_int('urdu'),         science=to_int('science'),
        islamiat=to_int('islamiat'), computer=to_int('computer'),
        physics=to_int('physics'),   chemistry=to_int('chemistry'),
        sst=to_int('sst'),           sindhi=to_int('sindhi'),
        drawing=to_int('drawing'),
        pak_studies=to_int('pak_studies'),
        phy_lab=to_int('phy_lab'),   chem_lab=to_int('chem_lab'),
        bio_lab=to_int('bio_lab'),   comp_lab=to_int('comp_lab'),
    )
    db.session.add(r)
    db.session.commit()
    return redirect(url_for('view_result', result_id=r.id))

@app.route('/result/<int:result_id>')
def view_result(result_id):
    if not logged_in():
        return redirect(url_for('login'))
    result  = Result.query.get_or_404(result_id)
    student = Student.query.filter_by(roll_no=result.roll_no).first()
    total, max_m, pct, grade, passed = calc_result(result)
    now = datetime.now().strftime("%d %B %Y, %I:%M %p")
    return render_template('result.html',
        result=result, student=student, role=session.get('role'),
        total_marks=total, max_marks=max_m,
        percentage=pct, overall_grade=grade, passed=passed, now=now)

# ──────────────────────────────────────────────────────────
#  COMPLAINTS
# ──────────────────────────────────────────────────────────

@app.route('/complaint', methods=['POST'])
def complaint():
    if not logged_in():
        return redirect(url_for('login'))
    msg = request.form.get('feedback', '').strip()
    if msg:
        db.session.add(Complaint(
            feedback=msg,
            date=date.today().strftime('%Y-%m-%d'),
            status='Pending',
            submitted_by=session.get('username', '')
        ))
        db.session.commit()
        flash('Your complaint has been submitted.', 'success')
    return redirect(url_for('dashboard') + '#tab-complaints')

@app.route('/resolve_complaint/<int:cid>')
def resolve_complaint(cid):
    if not is_admin():
        return redirect(url_for('login'))
    c = Complaint.query.get_or_404(cid)
    c.status = 'Resolved'
    db.session.commit()
    return redirect(url_for('dashboard') + '#tab-complaints')

# ──────────────────────────────────────────────────────────
#  PTM
# ──────────────────────────────────────────────────────────

@app.route('/schedule_ptm', methods=['POST'])
def schedule_ptm():
    if not is_admin():
        return redirect(url_for('login'))
    db.session.add(PTM(
        date=request.form.get('m_date'),
        time=request.form.get('m_time'),
        parent_info=request.form.get('p_info', '').strip()
    ))
    db.session.commit()
    flash('Meeting scheduled.', 'success')
    return redirect(url_for('dashboard') + '#tab-ptm')

@app.route('/delete_ptm/<int:mid>')
def delete_ptm(mid):
    if not is_admin():
        return redirect(url_for('login'))
    m = PTM.query.get_or_404(mid)
    db.session.delete(m)
    db.session.commit()
    return redirect(url_for('dashboard') + '#tab-ptm')

# ──────────────────────────────────────────────────────────
#  ATTENDANCE
# ──────────────────────────────────────────────────────────

@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    if not is_staff():
        return redirect(url_for('login'))
    roll_no  = request.form.get('roll_no', '').strip()
    att_date = request.form.get('att_date', '')
    status   = request.form.get('status', 'Present')
    student  = Student.query.filter_by(roll_no=roll_no).first()

    if not student:
        flash(f'No student found with Roll No: {roll_no}', 'error')
        return redirect(url_for('dashboard') + '#tab-attendance')

    existing = Attendance.query.filter_by(roll_no=roll_no, date=att_date).first()
    if existing:
        existing.status = status
        flash(f'Attendance updated for {student.name}.', 'info')
    else:
        db.session.add(Attendance(
            roll_no=roll_no, student_name=student.name,
            student_class=student.student_class,
            date=att_date, status=status
        ))
        flash(f'Attendance marked for {student.name}.', 'success')
    db.session.commit()
    return redirect(url_for('dashboard') + '#tab-attendance')

# ──────────────────────────────────────────────────────────
#  DISCIPLINE
# ──────────────────────────────────────────────────────────

@app.route('/add_discipline', methods=['POST'])
def add_discipline():
    if not is_staff():
        return redirect(url_for('login'))
    roll_no = request.form.get('roll_no', '').strip()
    month   = request.form.get('month', '')
    try:    score = max(0, min(100, int(request.form.get('score') or 0)))
    except: score = 0
    student  = Student.query.filter_by(roll_no=roll_no).first()
    existing = Discipline.query.filter_by(roll_no=roll_no, month=month).first()
    if existing:
        existing.score = score
    else:
        db.session.add(Discipline(
            roll_no=roll_no,
            student_name=student.name if student else 'N/A',
            student_class=student.student_class if student else 'N/A',
            month=month, score=score
        ))
    db.session.commit()
    flash('Discipline score saved.', 'success')
    return redirect(url_for('dashboard') + '#tab-discipline')

# ──────────────────────────────────────────────────────────
#  FEE
# ──────────────────────────────────────────────────────────

@app.route('/add_fee', methods=['POST'])
def add_fee():
    if not is_admin():
        return redirect(url_for('login'))
    roll_no = request.form.get('roll_no', '').strip()
    month   = request.form.get('fee_month', '')
    try:    amount = int(request.form.get('amount') or 0)
    except: amount = 0
    status  = request.form.get('fee_status', 'Unpaid')
    student = Student.query.filter_by(roll_no=roll_no).first()
    paid_date = date.today().strftime('%Y-%m-%d') if status == 'Paid' else ''

    existing = Fee.query.filter_by(roll_no=roll_no, month=month).first()
    if existing:
        existing.amount = amount
        existing.status = status
        existing.paid_date = paid_date
    else:
        db.session.add(Fee(
            roll_no=roll_no,
            student_name=student.name if student else 'N/A',
            student_class=student.student_class if student else 'N/A',
            month=month, amount=amount, status=status, paid_date=paid_date
        ))
    db.session.commit()
    flash('Fee record saved.', 'success')
    return redirect(url_for('dashboard') + '#tab-fees')

# ──────────────────────────────────────────────────────────
#  ANNOUNCEMENTS
# ──────────────────────────────────────────────────────────

@app.route('/add_announcement', methods=['POST'])
def add_announcement():
    if not is_admin():
        return redirect(url_for('login'))
    db.session.add(Announcement(
        title=request.form.get('ann_title', '').strip(),
        message=request.form.get('ann_message', '').strip(),
        category=request.form.get('ann_category', 'General'),
        date=date.today().strftime('%Y-%m-%d')
    ))
    db.session.commit()
    flash('Announcement published.', 'success')
    return redirect(url_for('dashboard') + '#tab-announcements')

@app.route('/delete_announcement/<int:aid>')
def delete_announcement(aid):
    if not is_admin():
        return redirect(url_for('login'))
    a = Announcement.query.get_or_404(aid)
    db.session.delete(a)
    db.session.commit()
    return redirect(url_for('dashboard') + '#tab-announcements')

# ──────────────────────────────────────────────────────────
#  HOMEWORK
# ──────────────────────────────────────────────────────────

@app.route('/add_homework', methods=['POST'])
def add_homework():
    if not is_staff():
        return redirect(url_for('login'))
    db.session.add(Homework(
        subject=request.form.get('hw_subject', '').strip(),
        description=request.form.get('hw_description', '').strip(),
        student_class=request.form.get('hw_class', ''),
        due_date=request.form.get('hw_due', ''),
        assigned_date=date.today().strftime('%Y-%m-%d'),
        status='Pending'
    ))
    db.session.commit()
    flash('Homework assigned.', 'success')
    return redirect(url_for('dashboard') + '#tab-homework')

@app.route('/mark_homework_done/<int:hid>')
def mark_homework_done(hid):
    if not is_staff():
        return redirect(url_for('login'))
    h = Homework.query.get_or_404(hid)
    h.status = 'Done'
    db.session.commit()
    return redirect(url_for('dashboard') + '#tab-homework')

@app.route('/delete_homework/<int:hid>')
def delete_homework(hid):
    if not is_staff():
        return redirect(url_for('login'))
    h = Homework.query.get_or_404(hid)
    db.session.delete(h)
    db.session.commit()
    return redirect(url_for('dashboard') + '#tab-homework')

# ──────────────────────────────────────────────────────────
#  TIMETABLE
# ──────────────────────────────────────────────────────────

@app.route('/add_timetable', methods=['POST'])
def add_timetable():
    if not is_admin():
        return redirect(url_for('login'))
    cls    = request.form.get('tt_class', '')
    day    = request.form.get('tt_day', '')
    period = request.form.get('tt_period', '')
    subj   = request.form.get('tt_subject', '').strip()
    teach  = request.form.get('tt_teacher', '').strip()
    tslot  = request.form.get('tt_time', '').strip()

    existing = Timetable.query.filter_by(student_class=cls, day=day, period=period).first()
    if existing:
        existing.subject = subj
        existing.teacher = teach
        existing.time_slot = tslot
    else:
        db.session.add(Timetable(
            student_class=cls, day=day, period=period,
            subject=subj, teacher=teach, time_slot=tslot
        ))
    db.session.commit()
    flash('Timetable entry saved.', 'success')
    return redirect(url_for('dashboard') + '#tab-timetable')

@app.route('/delete_timetable/<int:tid>')
def delete_timetable(tid):
    if not is_admin():
        return redirect(url_for('login'))
    t = Timetable.query.get_or_404(tid)
    db.session.delete(t)
    db.session.commit()
    return redirect(url_for('dashboard') + '#tab-timetable')

# ──────────────────────────────────────────────────────────
#  QR ATTENDANCE
# ──────────────────────────────────────────────────────────

@app.route('/qr_attendance')
def qr_attendance():
    return redirect(url_for('dashboard'))


# ──────────────────────────────────────────────────────────
#  TEACHER MANAGEMENT
# ──────────────────────────────────────────────────────────

@app.route('/add_teacher', methods=['POST'])
def add_teacher():
    if not is_admin():
        return redirect(url_for('login'))
    username = request.form.get('t_username', '').strip()
    password = request.form.get('t_password', '').strip()
    if not username or not password:
        flash('Username and password are required.', 'error')
        return redirect(url_for('dashboard') + '#tab-teachers')
    if User.query.filter_by(username=username).first():
        flash(f'Username "{username}" already exists.', 'error')
    else:
        db.session.add(User(
            username=username,
            password=generate_password_hash(password),
            role='teacher'
        ))
        db.session.commit()
        flash(f'Teacher "{username}" added successfully.', 'success')
    return redirect(url_for('dashboard') + '#tab-teachers')

@app.route('/delete_teacher/<int:uid>')
def delete_teacher(uid):
    if not is_admin():
        return redirect(url_for('login'))
    u = User.query.get_or_404(uid)
    if u.role != 'teacher':
        flash('You can only delete teacher accounts.', 'error')
        return redirect(url_for('dashboard') + '#tab-teachers')
    db.session.delete(u)
    db.session.commit()
    flash(f'Teacher "{u.username}" deleted.', 'success')
    return redirect(url_for('dashboard') + '#tab-teachers')

@app.route('/reset_teacher_password/<int:uid>', methods=['POST'])
def reset_teacher_password(uid):
    if not is_admin():
        return redirect(url_for('login'))
    u = User.query.get_or_404(uid)
    new_pw = request.form.get('new_password', '').strip()
    if not new_pw:
        flash('Password cannot be empty.', 'error')
        return redirect(url_for('dashboard') + '#tab-teachers')
    u.password = generate_password_hash(new_pw)
    db.session.commit()
    flash(f'Password for "{u.username}" updated.', 'success')
    return redirect(url_for('dashboard') + '#tab-teachers')

@app.route('/reset_parent_password/<int:uid>', methods=['POST'])
def reset_parent_password(uid):
    if not is_admin():
        return redirect(url_for('login'))
    u = User.query.get_or_404(uid)
    new_pw = request.form.get('new_password', '').strip()
    if not new_pw:
        flash('Password cannot be empty.', 'error')
        return redirect(url_for('dashboard') + '#tab-parents')
    u.password = generate_password_hash(new_pw)
    db.session.commit()
    flash(f'Password for "{u.username}" updated.', 'success')
    return redirect(url_for('dashboard') + '#tab-parents')

# ──────────────────────────────────────────────────────────
#  PTM RESPONSE (Parent accepts or declines)
# ──────────────────────────────────────────────────────────

@app.route('/ptm_respond/<int:ptm_id>', methods=['POST'])
def ptm_respond(ptm_id):
    if not logged_in():
        return redirect(url_for('login'))
    ptm = PTM.query.get_or_404(ptm_id)
    status = request.form.get('response_status', '')   # Accepted / Declined
    excuse = request.form.get('excuse', '').strip()
    parent_user = session.get('username')

    existing = PTMResponse.query.filter_by(ptm_id=ptm_id, parent_user=parent_user).first()
    if existing:
        existing.status    = status
        existing.excuse    = excuse
        existing.responded = date.today().strftime('%Y-%m-%d')
    else:
        db.session.add(PTMResponse(
            ptm_id=ptm_id, parent_user=parent_user,
            status=status, excuse=excuse,
            responded=date.today().strftime('%Y-%m-%d')
        ))
    db.session.commit()
    flash(f'Your response "{status}" has been sent to the admin.', 'success')
    return redirect(url_for('dashboard') + '#tab-ptm')

# ──────────────────────────────────────────────────────────
#  STARTUP
# ──────────────────────────────────────────────────────────

if __name__ == '__main__':
    with app.app_context():
        db.create_all()      # creates any missing tables
        migrate_db()         # adds missing columns to existing tables
        if not User.query.first():
            db.session.add(User(username='admin',
                password=generate_password_hash('admin123'), role='admin'))
            db.session.add(User(username='teacher1',
                password=generate_password_hash('teacher123'), role='teacher'))
            db.session.add(User(username='parent1',
                password=generate_password_hash('parent123'), role='parent'))
            db.session.commit()
            print('Default users created: admin/admin123, teacher1/teacher123, parent1/parent123')
    app.run(debug=True)