import os
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Student
from forms import RegisterForm, LoginForm, ProfileForm
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-only-key')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'  # created in instance/
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.route('/')
def home():
    return render_template('home.html', name="Kylle C. Tibong", section="BSECE-1C")

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash("Email already registered.")
            return redirect(url_for('register'))
        user = User(email=form.email.data,
                    password=generate_password_hash(form.password.data),
                    role=form.role.data)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful!")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('students'))
        flash("Invalid email or password.")
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route('/students')
@login_required
def students():
    rows = Student.query.order_by(Student.full_name).all()
    return render_template('students.html', students=rows)

@app.route('/add-student', methods=['POST'])
@login_required
def add_student():
    if current_user.role != 'admin':
        flash("Permission denied: Admin access required.")
        return redirect(url_for('students'))
    name, email = request.form['name'].strip(), request.form['email'].strip()
    if Student.query.filter_by(email=email).first():
        flash("A student with that email already exists.")
    else:
        db.session.add(Student(full_name=name, email=email))
        db.session.commit()
    return redirect(url_for('students'))

@app.route('/delete-student/<int:id>')
@login_required
def delete_student(id):
    if current_user.role != 'admin':
        flash("Permission denied: Admin access required.")
        return redirect(url_for('students'))
    db.session.delete(db.get_or_404(Student, id))
    db.session.commit()
    return redirect(url_for('students'))

UPLOAD_FOLDER = os.path.join(app.static_folder, 'uploads')

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = db.get_or_404(User, current_user.id)
    form = ProfileForm(obj=user)
    if form.validate_on_submit():
        user.display_name = form.display_name.data
        file = form.profile_pic.data
        if file and file.filename:
            ext = file.filename.rsplit('.', 1)[-1].lower()
            if ext not in {'jpg', 'jpeg', 'png'} or file.mimetype not in {'image/jpeg', 'image/png'}:
                flash("Invalid file format. Please upload a JPG or PNG image.")
                return redirect(url_for('profile'))
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            filename = secure_filename(f"user_{user.id}_{file.filename}")
            file.save(os.path.join(UPLOAD_FOLDER, filename))
            user.image_filename = filename
        db.session.commit()
        flash("Profile updated successfully!")
        return redirect(url_for('profile'))
    return render_template('profile.html', form=form, user=user)

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
