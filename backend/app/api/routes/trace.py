from fastapi import APIRouter
from app.core.run_log import get_events, reset_run
from app.api.schemas import TraceResponse, TraceEvent

router = APIRouter()

@router.get("/trace/{run_id}", response_model=TraceResponse)
def get_trace(run_id: str):
    events = get_events(run_id)
    return TraceResponse(events=[
        TraceEvent(run_id=e.run_id, node=e.node,
                   status=e.status, timestamp=e.timestamp)
        for e in events
    ])

@router.delete("/trace/{run_id}")
def reset_trace(run_id: str):
    reset_run(run_id)
    return {"status": "reset"}