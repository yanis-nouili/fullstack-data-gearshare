"""avis role et unicite par role

Revision ID: 69d173ae190c
Revises: 259d866e1b45
Create Date: 2026-12-16 15:32:23.218002

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '69d173ae190c'
down_revision: Union[str, None] = '259d866e1b45'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Colonne nullable d'abord : impossible de poser NOT NULL directement sur une table
    # qui contient deja des lignes (tous les avis V1 existants n'ont pas de role).
    op.add_column('avis', sa.Column('role', sa.String(length=20), nullable=True))
    # Backfill : en V1, tout avis existant est necessairement un avis "emprunteur" (seul
    # role possible avant cette migration).
    op.execute("UPDATE avis SET role = 'emprunteur' WHERE role IS NULL")
    op.alter_column('avis', 'role', nullable=False)

    op.drop_constraint('avis_reservation_id_unique', 'avis', type_='unique')
    op.create_unique_constraint(
        'avis_reservation_id_role_unique', 'avis', ['reservation_id', 'role']
    )
    op.create_check_constraint(
        'avis_role_valide', 'avis', "role IN ('emprunteur', 'proprietaire')"
    )


def downgrade() -> None:
    """Retour arriere NON totalement anodin : voir docs/features/notation-emprunteur/plan.md
    section 5. La contrainte restauree UNIQUE(reservation_id) interdit par construction qu'une
    reservation garde ses deux avis (emprunteur ET proprietaire) : les avis role='proprietaire'
    doivent etre supprimes pour que downgrade() soit executable. Jamais une suppression
    silencieuse : on compte et on logue avant de supprimer.
    """
    connection = op.get_bind()
    nombre_proprietaire = connection.execute(
        sa.text("SELECT count(*) FROM avis WHERE role = 'proprietaire'")
    ).scalar_one()
    if nombre_proprietaire > 0:
        print(
            f"ATTENTION : downgrade de la migration avis_role va supprimer "
            f"{nombre_proprietaire} avis 'proprietaire' (notation d'emprunteur), "
            "de maniere irreversible."
        )

    op.drop_constraint('avis_role_valide', 'avis', type_='check')
    op.drop_constraint('avis_reservation_id_role_unique', 'avis', type_='unique')
    connection.execute(sa.text("DELETE FROM avis WHERE role = 'proprietaire'"))
    op.create_unique_constraint('avis_reservation_id_unique', 'avis', ['reservation_id'])
    op.drop_column('avis', 'role')
