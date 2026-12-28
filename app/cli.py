from pathlib import Path
import click
from sqlalchemy.schema import CreateTable, CreateIndex
from sqlalchemy.dialects import postgresql
from app.extensions import db


def register_commands(app):
    @app.cli.command('init-db')
    def init_db():
        """Crea tablas faltantes. No elimina ni altera tablas existentes."""
        db.create_all()
        click.echo('Ocho tablas listas en PostgreSQL.')

    @app.cli.command('seed-demo')
    def seed():
        """Carga demostración sin duplicar claves naturales ni cambiar contraseñas existentes."""
        from app.seed import seed_demo
        try:
            seed_demo()
        except Exception as error:
            db.session.rollback()
            raise click.ClickException(str(error)) from error
        click.echo('Datos de demostración cargados; las cuentas existentes se conservaron.')

    @app.cli.command('check-db')
    def check_db():
        """Prueba conexión y muestra cantidades persistidas."""
        from sqlalchemy import text
        click.echo(db.session.scalar(text('SELECT version()')))
        for table in db.metadata.sorted_tables:
            click.echo(f'{table.name}: {db.session.scalar(db.select(db.func.count()).select_from(table))}')

    @app.cli.command('export-schema')
    def export_schema():
        """Genera esquema.sql desde los mismos modelos que usa init-db."""
        dialect = postgresql.dialect()
        parts = ['-- Generado desde app.models. Ejecutar solo sobre una base vacía.','BEGIN;']
        for table in db.metadata.sorted_tables:
            parts.append(str(CreateTable(table).compile(dialect=dialect))+';')
            for index in sorted(table.indexes,key=lambda x:x.name):
                parts.append(str(CreateIndex(index).compile(dialect=dialect))+';')
        parts.append('COMMIT;')
        path=Path(app.root_path).parent/'database'/'esquema.sql'
        path.write_text('\n\n'.join(parts)+'\n',encoding='utf-8')
        click.echo(str(path))
