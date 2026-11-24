"""Initialize configured SQLite or PostgreSQL schema."""
from .repository import initialize,get_engine

if __name__=='__main__':
    engine=get_engine(); initialize(engine); print(f'Initialized schema on {engine.url.render_as_string(hide_password=True)}')
