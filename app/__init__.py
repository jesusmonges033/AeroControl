"""Fábrica Flask: configura extensiones, seguridad, rutas y comandos."""
from flask import Flask, g, session, redirect, url_for, request, render_template
from flask_wtf.csrf import CSRFError
from app.extensions import db, csrf
from config import Config

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if not app.config.get('SECRET_KEY') or len(app.config['SECRET_KEY']) < 32:
        raise RuntimeError('Configure SECRET_KEY de al menos 32 caracteres en .env.')
    uri = app.config.get('SQLALCHEMY_DATABASE_URI') or ''
    if not uri.startswith('postgresql+psycopg://'):
        raise RuntimeError('Configure DATABASE_URL con postgresql+psycopg:// en .env.')
    db.init_app(app)
    csrf.init_app(app)
    from app.models import Usuario
    from app.routes.auth import auth
    from app.routes.main import main
    from app.cli import register_commands
    app.register_blueprint(auth)
    app.register_blueprint(main)
    register_commands(app)

    @app.before_request
    def protect_routes():
        g.user = None
        uid = session.get('user_id')
        if uid:
            user = db.session.get(Usuario, uid)
            if user and user.activo and session.get('auth_version') == user.auth_version:
                g.user = user
            else:
                session.clear()
        if request.endpoint not in ('auth.login','static') and not g.user:
            return redirect(url_for('auth.login'))

    @app.context_processor
    def context():
        from app.catalog import CATALOG
        user = getattr(g, 'user', None)
        return dict(catalog=CATALOG, can_write=user and user.rol.codigo in ('admin','operador'),
                    is_admin=user and user.rol.codigo == 'admin', display=display)

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'same-origin'
        if request.endpoint != 'static':
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return render_template('error.html', title='Formulario vencido', message='La sesión del formulario venció. Recargue la página e intente otra vez.'), 400

    for code, title, message in [(403,'Acceso restringido','Su rol no permite realizar esta acción.'),
                                  (404,'Registro no encontrado','Verifique la dirección o vuelva al panel.'),
                                  (413,'Solicitud demasiado grande','El formulario supera el tamaño permitido.')]:
        def handler(error, title=title, message=message, code=code):
            return render_template('error.html', title=title, message=message), code
        app.register_error_handler(code, handler)
    return app


def display(obj, field):
    from datetime import datetime
    key = field['name']
    if key == 'password':
        return 'Protegida'
    value = getattr(obj, key, '')
    if field['kind'] == 'fk':
        value = getattr(obj, key[:-3], '')
    if key == 'activo':
        return 'Activo' if value else 'Inactivo'
    if isinstance(value, datetime):
        return value.strftime('%d/%m/%Y %H:%M')
    return str(value) if value is not None else ''
