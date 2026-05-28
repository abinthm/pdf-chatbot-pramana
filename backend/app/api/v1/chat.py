import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.deps import get_chat_service
from app.schemas.chat import AskQuestionRequest, AskQuestionResponse
from app.services.chat_service import ChatService

router = APIRouter(tags=["chat"])


@router.post("/ask/", response_model=AskQuestionResponse)
def ask_question(
    payload: AskQuestionRequest,
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> dict:
    try:
        return service.ask(payload.question, payload.pdf_id, payload.match_count, payload.gemini_model)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/ask/stream/")
def ask_question_stream(
    payload: AskQuestionRequest,
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> StreamingResponse:
    def event_generator():
        try:
            for item in service.ask_stream(
                payload.question,
                payload.pdf_id,
                payload.match_count,
                payload.gemini_model,
            ):
                yield f"data: {json.dumps(item)}\n\n"
        except ValueError as exc:
            yield f"data: {json.dumps({'type': 'error', 'detail': str(exc)})}\n\n"
        except RuntimeError as exc:
            yield f"data: {json.dumps({'type': 'error', 'detail': str(exc)})}\n\n"
        except Exception as exc:
            import logging
            logging.getLogger("app.requests").exception("Error occurred in stream event_generator")
            yield f"data: {json.dumps({'type': 'error', 'detail': f'Internal server error: {str(exc)}'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
