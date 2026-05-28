from functools import wraps
from flask import session, redirect, url_for, flash


def check_logged_in(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'logged_in' in session:
            return func(*args, **kwargs)
        flash('Пожалуйста, войдите в систему.', 'warning')
        return redirect(url_for('login'))
    return wrapper
