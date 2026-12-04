from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import get_ai_service, require_role
from app.models.user import User
from app.schemas.ai import GenerateRequest, GenerateResponse
from app.services.ai_service import AIService

router = APIRouter(prefix="/api/ai", tags=["ai"])
teacher = require_role("teacher", "admin")


@router.post(
    "/generate-questions",
    response_model=GenerateResponse,
    summary="Мәтін бойынша тест сұрақтарын ұсыну (сақтамайды — мұғалім тексереді)",
)
def generate_questions(
    req: GenerateRequest,
    _: Annotated[User, Depends(teacher)],
    service: Annotated[AIService, Depends(get_ai_service)],
) -> GenerateResponse:
    return service.generate_questions(req)
