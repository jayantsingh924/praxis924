# Praxis924 — Alembic environment. Uses the app's engine + metadata so
# autogenerate compares migrations against the live SQLAlchemy models.
from logging.config import fileConfig

from alembic import context

from app.core.database import Base, engine

# Import every model module so its tables register on Base.metadata.
import app.models.user          # noqa: F401
import app.models.chat          # noqa: F401
import app.models.content       # noqa: F401
import app.models.progress      # noqa: F401
import app.models.achievement   # noqa: F401
import app.models.activity      # noqa: F401
import app.models.challenge     # noqa: F401
import app.models.follow        # noqa: F401
import app.models.contributions # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=engine.url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
