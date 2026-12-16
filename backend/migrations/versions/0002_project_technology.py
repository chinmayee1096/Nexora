"""Normalize project technology tags into relationship records."""
from alembic import op
import sqlalchemy as sa
import re

revision='0002_project_technology'
down_revision='0001_initial_schema'
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    inspector=sa.inspect(bind)
    if not inspector.has_table('project_technologies'):
        op.create_table('project_technologies',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('project_id',sa.Integer(),sa.ForeignKey('projects.id',ondelete='CASCADE'),nullable=False),sa.Column('name',sa.String(120),nullable=False))
        op.create_index('ix_project_technologies_project_id','project_technologies',['project_id'])
        op.create_index('ix_project_technologies_name','project_technologies',['name'])
    if inspector.has_table('projects'):
        projects=sa.table('projects',sa.column('id',sa.Integer),sa.column('technologies',sa.Text))
        tags=sa.table('project_technologies',sa.column('project_id',sa.Integer),sa.column('name',sa.String))
        for project in bind.execute(sa.select(projects.c.id,projects.c.technologies)):
            for tag in {x.strip() for x in re.split(r'[,;|]',project.technologies or '') if x.strip()}:
                exists=bind.execute(sa.select(tags.c.project_id).where(tags.c.project_id==project.id,tags.c.name==tag)).first()
                if not exists: bind.execute(tags.insert().values(project_id=project.id,name=tag))

def downgrade():
    if sa.inspect(op.get_bind()).has_table('project_technologies'):
        op.drop_index('ix_project_technologies_name',table_name='project_technologies')
        op.drop_index('ix_project_technologies_project_id',table_name='project_technologies')
        op.drop_table('project_technologies')
