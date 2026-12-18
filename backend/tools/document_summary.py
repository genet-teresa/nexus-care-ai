from llama_index.core import PromptTemplate


def summarize_pdf(index, short=False):
    if index is None:
        return "Please upload a PDF document first."

    style = (
        "Create concise study notes: a clear title, key terms with brief definitions, "
        "and the essential points as compact bullets. Keep it short and useful for revision."
        if short else
        "Write a thorough, easy-to-understand summary. Start with the central idea, "
        "then explain the major sections and how they connect. Define important terms, "
        "include key details and conclusions, and use clear headings and concise examples "
        "when the document supports them. Preserve important nuance; do not invent facts."
    )
    query_engine = index.as_query_engine(
        similarity_top_k=8,
        response_mode="compact",
        text_qa_template=PromptTemplate(
            template=(
                f"Use only the supplied document context. {style}\n\n"
                "Document context:\n{context_str}\n\n"
                "Task: {query_str}\n\n"
                "Answer:"
            )
        ),
    )
    response = query_engine.query("Summarize the uploaded document as a whole.")
    return str(response).strip() or "I couldn't create a summary from this document."
