from dataclasses import dataclass, field
from time import time
from typing import List, Dict

@dataclass
class RunEvent:
    run_id: str
    node: str
    status: str
    timestamp: float = field(default_factory=time)

_run_events: Dict[str, List[RunEvent]] = {}

def log_event(run_id: str, node: str, status: str):
    evt = RunEvent(run_id=run_id, node=node, status=status)
    _run_events.setdefault(run_id, []).append(evt)

def get_events(run_id: str) -> List[RunEvent]:
    return _run_events.get(run_id, [])

def reset_run(run_id: str):
    _run_events.pop(run_id, None)