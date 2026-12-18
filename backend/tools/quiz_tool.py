
import re


def generate_quiz(index, topic, number_of_questions=None):

    if index is None:
        return "Please upload a PDF first."

    if not topic or not topic.strip():
        return "Please enter a topic."

    requested_count = re.search(r"\b(\d{1,2})\s+(?:quiz(?:zes)?|questions?)\b", topic, re.I)
    if requested_count:
        number_of_questions = max(1, min(30, int(requested_count.group(1))))
    elif number_of_questions is None:
        number_of_questions = 10

    query_engine = index.as_query_engine(similarity_top_k=6, response_mode="compact")

    prompt = f"""
    Using only the uploaded document context, create exactly {number_of_questions}
    clear, educational quiz questions about: {topic}.
    Use varied question styles where useful. Number every question. For each one,
    provide four clearly labeled choices (A-D), then write "Correct answer: [letter]
    — [answer]" and a one-sentence explanation. Ensure each answer is supported
    by the document, avoid ambiguity, and do not repeat questions. If the document
    lacks enough information for this many questions, make as many distinct,
    well-supported questions as possible and state how many it could provide.
    """

    response = query_engine.query(prompt)

    return str(response)
