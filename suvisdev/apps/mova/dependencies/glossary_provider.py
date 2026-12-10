"""용어 사전 후보 DI — Repository + UseCase 조립."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.matrix.grid_oracle_database_manager import get_mova_db
from mova.adapter.outbound.pg.glossary_candidates_pg_repository import (
    GlossaryCandidatesPgRepository,
)
from mova.app.ports.input.glossary_candidates_use_case import GlossaryCandidatesUseCase
from mova.app.use_cases.glossary_candidates_interactor import GlossaryCandidatesInteractor


def get_glossary_candidates_use_case(
    db: AsyncSession = Depends(get_mova_db),
) -> GlossaryCandidatesUseCase:
    return GlossaryCandidatesInteractor(GlossaryCandidatesPgRepository(session=db))
