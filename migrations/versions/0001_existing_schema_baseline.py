"""Create the current Twiggy SQLAlchemy schema on a fresh database.

This bootstrap uses the repository's current model metadata. Future schema
changes should use explicit Alembic operations and must not edit this baseline.
"""
from alembic import op
from app.database import Base
from app import models, user_models, cart_models, order_models  # noqa: F401

revision = "0001_schema_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    Base.metadata.create_all(bind=op.get_bind(), checkfirst=True)


def downgrade():
    Base.metadata.drop_all(bind=op.get_bind(), checkfirst=True)
