"""${message}

Revision ID: ${up_revision}
"""
from alembic import op
import sqlalchemy as sa
${up_revision_cmd}
${down_revision_cmd}

def upgrade():
    ${upgrades if upgrades else "pass"}

def downgrade():
    ${downgrades if downgrades else "pass"}
