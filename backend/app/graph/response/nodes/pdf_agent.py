import json
import os

from app.services.pdf.pdf_generator import generate_pdf_report


def pdf_agent_node(state):
    pdf_data = state.get("pdf_data")
    thread_id = state.get("thread_id", "default")
    report_id = state.get("report_id") or thread_id

    if not pdf_data:
        return {}

    pdf_path = generate_pdf_report(pdf_data, report_id)
    meta_path = os.path.splitext(pdf_path)[0] + ".json"
    pdf_url = state.get("pdf_url") or f"/api/v1/report/{report_id}"
    download_name = pdf_data.get(
        "report_download_name",
        f"flood_risk_{report_id}.pdf",
    )

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "thread_id": thread_id,
                "report_id": report_id,
                "pdf_url": pdf_url,
                "report_download_name": download_name,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    return {
        "pdf_url": pdf_url,
        "pdf_download_name": download_name,
        "report_id": report_id,
    }







# from __future__ import annotations

# import json
# import os
# from typing import Dict, Any

# from app.graph.response.state import ResponseState
# from app.services.pdf.pdf_generator import generate_pdf_report


# def pdf_agent_node(state: ResponseState) -> Dict[str, Any]:
#     pdf_data = state.get("pdf_data")
#     thread_id = state.get("thread_id", "default")

#     if not pdf_data:
#         return {"pdf_url": state.get("pdf_url"), "pdf_download_name": state.get("pdf_download_name")}

#     pdf_path = generate_pdf_report(pdf_data, thread_id)
#     meta_path = os.path.splitext(pdf_path)[0] + ".json"

#     meta = {
#         "thread_id": thread_id,
#         "pdf_url": state.get("pdf_url") or f"/api/v1/report/{thread_id}",
#         "report_download_name": pdf_data.get("report_download_name", f"flood-risk_{thread_id}.pdf"),
#     }

#     with open(meta_path, "w", encoding="utf-8") as f:
#         json.dump(meta, f, ensure_ascii=False, indent=2)

#     return {
#         "pdf_url": meta["pdf_url"],
#         "pdf_download_name": meta["report_download_name"],
#     }











# from typing import Dict, Any

# from app.services.pdf.pdf_generator import generate_pdf_report
# from app.graph.response.state import ResponseState


# def pdf_agent_node(state: ResponseState) -> Dict[str, Any]:
#     pdfdata = state.get("pdf_data")
#     thread_id = state.get("thread_id", "default")

#     if not pdfdata:
#         return {}

#     pdf_path = generate_pdf_report(pdfdata, thread_id)
#     pdf_url = f"/reports/{thread_id}.pdf"

#     return {
#         "pdf_url": pdf_url,
#     }
