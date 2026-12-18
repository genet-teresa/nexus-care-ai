
def generate_report(index, question):

    if index is None:
        return "Please upload a PDF document first."

    retriever = index.as_retriever(similarity_top_k=5)
    nodes = retriever.retrieve(question)

    if not nodes:
        return "No relevant information found in the PDF."

    information = "\n\n".join(node.text for node in nodes)

    return (
        "DOCUMENT REPORT\n\n"
        f"Topic: {question}\n\n"
        "Key Information:\n"
        f"{information}\n\n"
        "End of Report"
    )
