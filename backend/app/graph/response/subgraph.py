from langgraph.graph import StateGraph, END
from app.graph.response.state import ResponseState
from app.graph.response.nodes.response_supervisor import response_supervisor_node
from app.graph.response.nodes.chat_agent import chat_agent_node
from app.graph.response.nodes.pdf_agent import pdf_agent_node


def build_response_graph():
    graph = StateGraph(ResponseState)

    graph.add_node("response_supervisor", response_supervisor_node)
    graph.add_node("chat_agent", chat_agent_node)
    graph.add_node("pdf_agent", pdf_agent_node)

    graph.set_entry_point("response_supervisor")

    graph.add_edge("response_supervisor", "chat_agent")

    def route_after_chat(state: ResponseState) -> str:
        return "pdf" if state.get("pdf_data") else "end"

    graph.add_conditional_edges(
        "chat_agent",
        route_after_chat,
        {
            "pdf": "pdf_agent",
            "end": END,
        },
    )

    graph.add_edge("pdf_agent", END)

    return graph.compile()


response_graph = build_response_graph()


#working on 19th May 1 pm
# # app/graph/response/subgraph.py
# from langgraph.graph import StateGraph, END
# from app.graph.response.state import ResponseState
# from app.graph.response.nodes.response_supervisor import response_supervisor_node
# from app.graph.response.nodes.chat_agent import chat_agent_node
# from app.graph.response.nodes.pdf_agent import pdf_agent_node


# def build_response_graph():
#     """
#     Response subgraph:

#       response_supervisor
#          |
#          | (chat_only)  -> chat_agent -> END
#          | (with_pdf)   -> chat_agent -> pdf_agent -> END
#     """
#     graph = StateGraph(ResponseState)

#     graph.add_node("response_supervisor", response_supervisor_node)
#     graph.add_node("chat_agent", chat_agent_node)
#     graph.add_node("pdf_agent", pdf_agent_node)

#     graph.set_entry_point("response_supervisor")

#     def route_output(state: ResponseState) -> str:
#         return "with_pdf" if state.get("pdf_data") else "chat_only"

#     graph.add_conditional_edges(
#         "response_supervisor",
#         route_output,
#         {
#             "with_pdf": "chat_agent",
#             "chat_only": "chat_agent",
#         },
#     )

#     graph.add_edge("chat_agent", "pdf_agent")
#     graph.add_edge("pdf_agent", END)

#     return graph.compile()


# response_graph = build_response_graph()