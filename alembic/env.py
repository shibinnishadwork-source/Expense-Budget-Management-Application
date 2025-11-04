# alembic/env.py

import sys
from pathlib import Path
from logging.config import fileConfig

from sqlalchemy import create_engine, pool
from sqlalchemy.engine import Engine
from alembic import context

# Add project root to Python path so "app" can be imported
sys.path.append(str(Path(__file__).resolve().parent.parent))

# Import your models AFTER fixing the path
from app.models import Base

# Alembic Config object
config = context.config

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url():
    """Get sync-compatible URL from alembic.ini (convert aiosqlite → sqlite)"""
    url = config.get_main_option("sqlalchemy.url")
    # Convert async URL to sync for Alembic
    if url.startswith("sqlite+aiosqlite://"):
        return url.replace("sqlite+aiosqlite://", "sqlite://")
    elif url.startswith("sqlite://"):
        return url
    else:
        # For PostgreSQL/MySQL, you'd handle differently
        raise ValueError(f"Unsupported URL for Alembic: {url}")


def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    context.configure(
        url=get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode."""
    connectable: Engine = create_engine(
        get_url(),
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()