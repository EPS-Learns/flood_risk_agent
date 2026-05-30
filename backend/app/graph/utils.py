from functools import wraps
from app.core.run_log import log_event

def traced(node_name: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(state, *args, **kwargs):
            run_id = state.get("thread_id", "default")
            log_event(run_id, node_name, "started")
            try:
                result = fn(state, *args, **kwargs)
                log_event(run_id, node_name, "finished")
                return result
            except Exception:
                log_event(run_id, node_name, "error")
                raise
        return wrapper
    return decorator