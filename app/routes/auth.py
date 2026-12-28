from flask import Blueprint, render_template, request, session, redirect, url_for, flash, g
from app.extensions import db
from app.models import Usuario

auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET','POST'])
def login():
    if g.user:
        return redirect(url_for('main.dashboard'))
    if request.method == 'POST':
        user = db.session.scalar(db.select(Usuario).where(Usuario.username == request.form.get('username','').strip().lower()))
        password = request.form.get('password','')
        if user and user.activo and len(password) <= 128 and user.check_password(password):
            session.clear()
            session['user_id'] = user.id
            session['auth_version'] = user.auth_version
            session.permanent = True
            return redirect(url_for('main.dashboard'))
        flash('Usuario o contraseña incorrectos, o cuenta inactiva.', 'danger')
    return render_template('login.html', title='Iniciar sesión')

@auth.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))

@auth.route('/mi-clave', methods=['GET','POST'])
def password():
    if request.method == 'POST':
        old = request.form.get('actual','')
        new = request.form.get('nueva','')
        if not g.user.check_password(old):
            flash('La contraseña actual no es correcta.', 'danger')
        elif not 10 <= len(new) <= 128 or new != request.form.get('confirmacion'):
            flash('La nueva contraseña debe tener entre 10 y 128 caracteres y coincidir con la confirmación.', 'danger')
        else:
            from app.services import lock_writes
            lock_writes()
            db.session.refresh(g.user)
            if not g.user.check_password(old):
                db.session.rollback()
                flash('La contraseña cambió en otra sesión. Intente de nuevo.', 'danger')
            else:
                g.user.set_password(new)
                g.user.auth_version += 1
                db.session.commit()
                session['auth_version'] = g.user.auth_version
                flash('Contraseña actualizada. Las otras sesiones fueron invalidadas.', 'success')
                return redirect(url_for('main.dashboard'))
    return render_template('password.html', title='Cambiar contraseña')
