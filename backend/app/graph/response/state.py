from typing import TypedDict, Optional, List, Dict, Any


class ResponseState(TypedDict, total=False):
    messages: List[str]
    intent: str
    predictions: Dict[str, Any]
    feature_importance: List[Dict[str, Any]]
    thread_id: str
    run_id: str
    report_id: str
    lat: Optional[float]
    lon: Optional[float]
    date: Optional[str]
    chat_response: Optional[str]
    pdf_data: Optional[Dict[str, Any]]
    pdf_url: Optional[str]
    pdf_download_name: Optional[str]