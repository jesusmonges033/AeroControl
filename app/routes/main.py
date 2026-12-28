from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, g, session
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.catalog import CATALOG, ADMIN_ONLY
from app.models import Aeronave, Piloto, Vuelo, Usuario
from app.services import lock_writes, parse_fields, validate_flight, validate_resource

main = Blueprint('main', __name__)

def spec_for(module, write=False):
    spec = CATALOG.get(module)
    if not spec:
        abort(404)
    if module in ADMIN_ONLY and g.user.rol.codigo != 'admin':
        abort(403)
    if write and g.user.rol.codigo == 'consulta':
        abort(403)
    return spec

@main.get('/')
def dashboard():
    def count(model, condition=None):
        q = db.select(db.func.count()).select_from(model)
        return db.session.scalar(q.where(condition) if condition is not None else q)
    stats = [('Aeronaves',count(Aeronave)),('Pilotos',count(Piloto)),('Vuelos registrados',count(Vuelo)),
             ('Programados',count(Vuelo,Vuelo.estado == 'Programado')),('Finalizados',count(Vuelo,Vuelo.estado == 'Finalizado'))]
    flights = db.session.scalars(db.select(Vuelo).order_by(Vuelo.id.desc()).limit(6)).all()
    return render_template('dashboard.html', title='Dashboard', stats=stats, flights=flights)

@main.get('/<module>')
def listing(module):
    spec = spec_for(module)
    model = spec['model']
    query = db.select(model)
    search = request.args.get('q','').strip()[:120]
    if search:
        # Escapa comodines para que la búsqueda sea literal y predecible.
        pattern = '%' + search.replace('\\','\\\\').replace('%','\\%').replace('_','\\_') + '%'
        columns = [getattr(model, f['name']) for f in spec['fields'] if f['kind'] in ('text','email')]
        if module == 'aeronaves':
            from app.models import TipoAeronave
            query = query.join(TipoAeronave)
            columns += [TipoAeronave.modelo,TipoAeronave.fabricante]
        query = query.where(or_(*(c.ilike(pattern, escape='\\') for c in columns)))
    if module == 'vuelos' and request.args.get('estado'):
        query = query.where(Vuelo.estado == request.args['estado'])
    try:
        page = max(1, int(request.args.get('page',1)))
    except ValueError:
        page = 1
    pagination = db.paginate(query.order_by(model.id.desc()), page=page, per_page=12, error_out=False)
    fields = [f for f in spec['fields'] if f['name'] not in ('password','observaciones','direccion')]
    return render_template('listing.html', title=spec['title'], module=module, spec=spec,
                           fields=fields, pagination=pagination, search=search)

@main.get('/<module>/<int:id>')
def detail(module,id):
    spec = spec_for(module)
    obj = db.get_or_404(spec['model'],id)
    return render_template('detail.html', title=f"{spec['title']} · Detalle", module=module,spec=spec,obj=obj)

@main.route('/<module>/nuevo', methods=['GET','POST'])
@main.route('/<module>/<int:id>/editar', methods=['GET','POST'])
def edit(module,id=None):
    spec = spec_for(module,write=True)
    if module == 'roles' and id is None:
        abort(403)
    obj = db.get_or_404(spec['model'],id) if id else None
    if request.method == 'POST':
        try:
            lock_writes()
            if obj:
                db.session.refresh(obj)
            values = parse_fields(spec,request.form,obj)
            if module == 'vuelos':
                if obj and request.form.get('version') != str(obj.version):
                    raise ValueError('El vuelo cambió en otra sesión. Vuelva a abrirlo antes de guardar.')
                validate_flight(values,obj)
            validate_resource(spec['model'],values,obj)
            if module == 'usuarios' and obj and obj.id == g.user.id:
                if not values['activo'] or values['rol_id'] != obj.rol_id:
                    raise ValueError('No puede desactivar su propia cuenta ni cambiar su propio rol.')
            if not obj:
                obj = spec['model']()
                db.session.add(obj)
            for key,value in values.items():
                setattr(obj,key,value)
            if module == 'vuelos':
                obj.version = (obj.version or 0) + 1
            if module == 'usuarios':
                obj.auth_version = (obj.auth_version or 0) + 1
            db.session.commit()
            if module == 'usuarios' and obj.id == g.user.id:
                session['auth_version'] = obj.auth_version
            flash('Registro guardado correctamente.', 'success')
            return redirect(url_for('main.detail',module=module,id=obj.id))
        except ValueError as error:
            db.session.rollback()
            flash(str(error),'danger')
        except IntegrityError:
            db.session.rollback()
            flash('No se pudo guardar: existe un valor único duplicado o una referencia inválida.', 'danger')
    choices = {}
    for f in spec['fields']:
        if f['kind'] == 'fk':
            choices[f['name']] = db.session.scalars(db.select(f['options']).order_by(f['options'].id)).all()
    values = {}
    for f in spec['fields']:
        key = f['name']
        value = getattr(obj,key,'') if obj and key != 'password' else ''
        if f['kind'] == 'datetime-local' and value:
            value = value.strftime('%Y-%m-%dT%H:%M')
        if key == 'activo':
            value = 'Activo' if not obj or obj.activo else 'Inactivo'
        if request.method == 'POST' and key != 'password':
            value = request.form.get(key,'')
        values[key] = value
    return render_template('form.html', title=('Editar' if id else 'Nuevo registro')+' · '+spec['title'],
                           module=module,spec=spec,obj=obj,choices=choices,values=values)

@main.post('/<module>/<int:id>/eliminar')
def delete(module,id):
    spec = spec_for(module,write=True)
    if module in ('vuelos','roles'):
        abort(403)
    lock_writes()
    obj = db.get_or_404(spec['model'],id)
    try:
        if module == 'usuarios':
            if obj.id == g.user.id:
                raise ValueError('No puede eliminar su propia cuenta.')
            validate_resource(Usuario,dict(rol_id=obj.rol_id,activo=False),obj)
        db.session.delete(obj)
        db.session.commit()
        flash('Registro eliminado correctamente.','success')
    except ValueError as error:
        db.session.rollback()
        flash(str(error),'danger')
    except IntegrityError:
        db.session.rollback()
        flash('No se puede eliminar: el registro tiene relaciones. Conserve el historial o cambie su estado.','danger')
    return redirect(url_for('main.listing',module=module))
