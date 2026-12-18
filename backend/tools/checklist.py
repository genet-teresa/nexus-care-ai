
def generate_checklist(index, question):

    if index is None:
        return "Please upload a PDF document first."

    retriever = index.as_retriever(similarity_top_k=5)
    nodes = retriever.retrieve(question)

    if not nodes:
        return "No relevant information found in the PDF."

    information = "\n\n".join(node.text for node in nodes)

    checklist = [
        line.strip()
        for line in information.split("\n")
        if line.strip()
    ]

    if not checklist:
        return "No checklist items could be generated."

    return "CHECKLIST\n\n" + "\n".join(
        f"- [ ] {item}" for item in checklist[:10]
    )
