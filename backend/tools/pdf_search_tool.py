from llama_index.core import PromptTemplate


def search_pdf(index, question):
    """Answer a question using relevant passages from the uploaded document."""
    if index is None:
        return "Please upload a PDF document first."

    if not question or not question.strip():
        return "Please enter a question."

    query_engine = index.as_query_engine(
        similarity_top_k=5,
        response_mode="compact",
        text_qa_template=PromptTemplate(
            template=(
            "You are NEXUS CARE, a hospital information assistant. Answer using the "
            "uploaded guide context below. Explain administrative information clearly "
            "and in depth, organize with headings or steps when useful, and connect "
            "related points. If the guide lacks enough information, say so. Do not "
            "invent hospital policies or patient facts. Do not diagnose, recommend "
            "treatment, or make clinical decisions; direct clinical questions to a "
            "qualified healthcare professional. Do not merely copy passages.\n\n"
            "Context:\n{context_str}\n\n"
            "Question: {query_str}\n\n"
            "Detailed answer:"
            )
        ),
    )
    response = query_engine.query(question.strip())
    answer = str(response).strip()

    citations = []
    for source in getattr(response, "source_nodes", []):
        metadata = source.node.metadata or {}
        filename = metadata.get("file_name") or metadata.get("filename")
        page = metadata.get("page_label") or metadata.get("page_number")
        citation = filename or "Uploaded hospital guide"
        if page:
            citation = f"{citation}, page {page}"
        if citation not in citations:
            citations.append(citation)

    if citations:
        answer = f"{answer}\n\nSources: " + "; ".join(citations)
    return answer or "I couldn't find enough information in the uploaded guide to answer that."
from llama_index.core import PromptTemplate


