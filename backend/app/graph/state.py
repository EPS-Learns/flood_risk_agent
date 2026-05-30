from typing import TypedDict, Optional, Dict, Any, List


class AgentState(TypedDict, total=False):
    messages: List[str]
    lat: Optional[float]
    lon: Optional[float]
    date: Optional[str]
    intent: Optional[str]
    thread_id: Optional[str]
    run_id: Optional[str]
    needs_prediction: Optional[bool]

    predictions: Optional[Dict[str, Any]]
    feature_importance: Optional[list]

    chat_response: Optional[str]
    pdf_url: Optional[str]


# from typing import Optional, List, Dict, Any, Annotated
# from typing_extensions import TypedDict
# from operator import add


# class AgentState(TypedDict, total=False):
#     messages: Annotated[List[Any], add]

#     lat: Optional[float]
#     lon: Optional[float]
#     date: Optional[str]
#     location_query: Optional[str]
#     resolved_location_name: Optional[str]

#     intent: Optional[str]
#     needs_prediction: Optional[bool]
#     thread_id: Optional[str]

#     predictions: Optional[Dict[str, Any]]
#     feature_importance: Optional[List[Dict[str, Any]]]

#     chat_response: Optional[str]
#     pdf_url: Optional[str]
#     pdf_data: Optional[Dict[str, Any]]

#     date_resolution_note: Optional[str]
    
#working on 19th May 1 pm
# from typing import TypedDict, Optional, List, Dict, Any

# class AgentState(TypedDict, total=False):
#     messages: List[Any]

#     lat: Optional[float]
#     lon: Optional[float]
#     date: Optional[str]
#     location_query: Optional[str]

#     intent: Optional[str]
#     needs_prediction: Optional[bool]
#     thread_id: Optional[str]

#     predictions: Optional[Dict[str, Any]]
#     feature_importance: Optional[List[Dict[str, Any]]]

#     chat_response: Optional[str]
#     pdf_url: Optional[str]

#working on 18th may 1 pm
# from typing import TypedDict, Optional, List, Dict, Any


# class AgentState(TypedDict, total=False):
#     messages: List[Dict[str, Any]]
#     lat: Optional[float]
#     lon: Optional[float]
#     date: Optional[str]
#     intent: Optional[str]
#     thread_id: Optional[str]
#     predictions: Optional[Dict[str, Any]]
#     feature_importance: Optional[List[Dict[str, Any]]]
#     chat_response: Optional[str]
#     pdf_url: Optional[str]