"""Metadatos compartidos por formularios y listados, con lista explícita de campos."""
from app.models import Rol, Usuario, TipoAeronave, Aeronave, Piloto, Aeropuerto, Cliente, Vuelo

def field(name, label, kind='text', options=None, required=True):
    return dict(name=name, label=label, kind=kind, options=options, required=required)

CATALOG = {
 'aeronaves': dict(model=Aeronave,title='Aeronaves',subtitle='Flota ejecutiva y estado operativo',fields=[
 field('matricula','Matrícula'),field('tipo_id','Tipo de aeronave','fk',TipoAeronave),
 field('estado','Estado operativo','select',['Operativa','Mantenimiento','Inactiva'])]),
 'tipos': dict(model=TipoAeronave,title='Tipos de aeronave',subtitle='Modelos y capacidad estándar de la flota',fields=[
 field('fabricante','Fabricante'),field('modelo','Modelo'),field('capacidad','Capacidad de pasajeros','number')]),
 'pilotos': dict(model=Piloto,title='Pilotos',subtitle='Tripulación y disponibilidad administrativa',fields=[
 field('nombre','Nombre y apellido'),field('licencia','Número de licencia'),field('nacionalidad','Nacionalidad'),field('email','Correo electrónico','email'),
 field('estado','Disponibilidad','select',['Disponible','No disponible'])]),
 'aeropuertos': dict(model=Aeropuerto,title='Aeropuertos',subtitle='Directorio de destinos y bases de operación',fields=[
 field('icao','Código ICAO'),field('nombre','Nombre'),field('ciudad','Ciudad'),field('pais','País')]),
 'clientes': dict(model=Cliente,title='Clientes',subtitle='Personas y empresas que confían en nuestra operación',fields=[
 field('nombre','Nombre o razón social'),field('email','Correo electrónico','email'),field('telefono','Teléfono'),field('direccion','Dirección')]),
 'usuarios': dict(model=Usuario,title='Usuarios',subtitle='Cuentas, roles y acceso al sistema',fields=[
 field('nombre','Nombre'),field('username','Usuario'),field('email','Correo electrónico','email'),field('rol_id','Rol','fk',Rol),
 field('activo','Estado','select',['Activo','Inactivo']),field('password','Contraseña','password',required=False)]),
 'roles': dict(model=Rol,title='Roles',subtitle='Permisos predefinidos; nombre y descripción editables',fields=[
 field('nombre','Nombre'),field('descripcion','Descripción')]),
 'vuelos': dict(model=Vuelo,title='Vuelos',subtitle='Planificación y seguimiento de operaciones · horarios UTC',fields=[
 field('numero','Número de vuelo'),field('aeronave_id','Aeronave','fk',Aeronave),field('piloto_id','Piloto','fk',Piloto),
 field('cliente_id','Cliente','fk',Cliente),field('origen_id','Origen','fk',Aeropuerto),field('destino_id','Destino','fk',Aeropuerto),
 field('salida','Salida UTC','datetime-local'),field('llegada','Llegada estimada UTC','datetime-local'),
 field('estado','Estado del vuelo','select',['Programado','En curso','Finalizado','Cancelado']),field('observaciones','Observaciones','textarea',required=False)])
}
ADMIN_ONLY = {'usuarios','roles','tipos'}
