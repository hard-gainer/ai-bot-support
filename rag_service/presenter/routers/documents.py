import logging

from fastapi import APIRouter, HTTPException

from presenter.models import IngestRequest, IngestResponse
from usecases.ingest_usecase import IngestUseCase

logger = logging.getLogger(__name__)


def create_router(ingest_usecase: IngestUseCase) -> APIRouter:
    router = APIRouter(prefix="/documents", tags=["documents"])

    @router.post("/ingest", response_model=IngestResponse)
    async def ingest_document(request: IngestRequest) -> IngestResponse:
        try:
            if request.text:
                source_name = request.source_name or "direct_input"
                count = await ingest_usecase.execute_text(request.text, source_name=source_name)
                return IngestResponse(chunks_count=count, source_name=source_name)

            if request.s3_key:
                count = await ingest_usecase.execute_s3(request.s3_key)
                return IngestResponse(chunks_count=count, source_name=request.s3_key)

        except Exception as exc:
            logger.exception("Ingest failed")
            raise HTTPException(
                status_code=500,
                detail=f"{type(exc).__name__}: {exc}",
            ) from exc

        raise HTTPException(
            status_code=400,
            detail="Provide either 'text' for direct ingestion or 's3_key' to load from S3.",
        )

    return router
