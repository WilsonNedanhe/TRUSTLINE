import logging
from fastapi import APIRouter, HTTPException, status

from app.models.schemas import AnalyzeRequest, AnalyzeResponse, ErrorResponse
from app.services.analyzer import analyze_message
from app.core.security import InputValidationError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analyze", tags=["Analysis"])


@router.post(
    "",
    response_model=AnalyzeResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid input"},
        422: {"description": "Validation error"},
        500: {"model": ErrorResponse, "description": "Analysis failed"},
    },
    summary="Analyze a message for fraud",
    description=(
        "Submit a mobile-money or SMS message for fraud analysis. "
        "Returns a verdict, identified red flags, risk explanation, "
        "and recommended actions. Supports English, Shona, and Ndebele responses."
    ),
)
async def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    try:
        result = await analyze_message(
            message=request.message,
            language=request.language,
        )
        return result
    except InputValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("Unexpected error during analysis")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Analysis failed. Please try again.",
        )
