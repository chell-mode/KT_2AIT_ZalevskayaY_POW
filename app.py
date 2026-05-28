import os
import hashlib
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from DBcm import UseDatabase
from checker import check_logged_in

app = Flask(__name__)
app.secret_key = 'my-secret-key-12345'

basedir = os.path.abspath(os.path.dirname(__file__))
app.config['dbconfig'] = os.path.join(basedir, 'notes.db')


def setup_database():
    with UseDatabase(app.config['dbconfig']) as cursor:
        cursor.execute("""create table if not exists users
                          (id integer primary key autoincrement,
                           username text not null unique,
                           email text not null unique,
                           password text not null)""")
        cursor.execute("""create table if not exists notes
                          (id integer primary key autoincrement,
                           title text not null,
                           content text not null,
                           created_at timestamp default current_timestamp,
                           user_id integer not null)""")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        with UseDatabase(app.config['dbconfig']) as cursor:
            _SQL = "select id from users where username = ? or email = ?"
            cursor.execute(_SQL, (username, email))
            existing_user = cursor.fetchone()

            if existing_user:
                flash('Пользователь с таким именем или email уже существует.', 'danger')
                return redirect(url_for('register'))

            _SQL = "insert into users (username, email, password) values (?, ?, ?)"
            cursor.execute(_SQL, (username, email, hash_password(password)))

        flash('Регистрация прошла успешно! Теперь вы можете войти.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        with UseDatabase(app.config['dbconfig']) as cursor:
            _SQL = "select id, username, password from users where username = ?"
            cursor.execute(_SQL, (username,))
            user = cursor.fetchone()

        if user and user[2] == hash_password(password):
            session['logged_in'] = True
            session['user_id'] = user[0]
            session['username'] = user[1]
            flash('Вы успешно вошли!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Неверное имя пользователя или пароль.', 'danger')
            return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('user_id', None)
    session.pop('username', None)
    flash('Вы вышли из системы.', 'info')
    return redirect(url_for('index'))


@app.route('/dashboard')
@check_logged_in
def dashboard():
    with UseDatabase(app.config['dbconfig']) as cursor:
        _SQL = """select id, title, content, created_at from notes
                  where user_id = ? order by created_at desc"""
        cursor.execute(_SQL, (session['user_id'],))
        rows = cursor.fetchall()

    notes = []
    for row in rows:
        notes.append({
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'created_at': datetime.strptime(row[3], '%Y-%m-%d %H:%M:%S'),
        })

    return render_template('dashboard.html', username=session['username'], notes=notes)


@app.route('/add_note', methods=['POST'])
@check_logged_in
def add_note():
    title = request.form['title']
    content = request.form['content']

    if title and content:
        with UseDatabase(app.config['dbconfig']) as cursor:
            _SQL = "insert into notes (title, content, user_id) values (?, ?, ?)"
            cursor.execute(_SQL, (title, content, session['user_id']))
        flash('Заметка добавлена!', 'success')
    else:
        flash('Заголовок и содержание не могут быть пустыми.', 'danger')

    return redirect(url_for('dashboard'))


@app.route('/delete_note/<int:note_id>')
@check_logged_in
def delete_note(note_id):
    with UseDatabase(app.config['dbconfig']) as cursor:
        _SQL = "select user_id from notes where id = ?"
        cursor.execute(_SQL, (note_id,))
        note = cursor.fetchone()

        if note and note[0] == session['user_id']:
            _SQL = "delete from notes where id = ?"
            cursor.execute(_SQL, (note_id,))
            flash('Заметка удалена.', 'success')
        else:
            flash('У вас нет прав на удаление этой заметки.', 'danger')

    return redirect(url_for('dashboard'))


if __name__ == '__main__':
    setup_database()
    app.run(debug=True)
