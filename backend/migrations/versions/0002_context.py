"""Session preferences for existing installations."""
from alembic import op
from app.models_conversations import OrderingContext

revision = "0002_context"
down_revision = "0001_initial"

def upgrade():
    OrderingContext.__table__.create(op.get_bind(),checkfirst=True)

def downgrade():
    OrderingContext.__table__.drop(op.get_bind(),checkfirst=True)
