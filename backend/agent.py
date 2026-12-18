
from tools.pdf_search_tool import search_pdf
from tools.quiz_tool import generate_quiz
from tools.progress_tool import save_progress, get_progress
from tools.document_summary import summarize_pdf
from tools.checklist import generate_checklist
from tools.report import generate_report


MAX_STEPS = 3


def run_agent(index, question):

    # Validate the question
    if not question or not question.strip():
        return "Please enter a question."

    question = question.strip()
    question_lower = question.lower().strip("!.,? ")

    # 1. Greetings and normal conversation
    greetings = [
        "hi", "hello", "hey",
        "good morning", "good afternoon", "good evening"
    ]

    if question_lower in greetings or question_lower.startswith((
        "hi ", "hello ", "hey ", "good morning ", "good afternoon ", "good evening "
    )):
        return (
            "Hello! Welcome to NEXUS CARE. I can help find hospital information in uploaded guides, "
            "look up demo patient records, and check doctor availability. What do you need help with?"
        )

    if question_lower in ["thanks", "thank you", "thanks a lot"]:
        return "You're welcome! What would you like to explore next?"

    if question_lower in ["how are you", "how are you doing", "what's up", "how's it going"]:
        return "I'm doing well, thanks for asking! What would you like to talk about or learn today?"

    if question_lower in ["who are you", "what are you"]:
        return (
            "I'm NEXUS CARE, a hospital information assistant prototype. "
            "I can search uploaded hospital guides and help with demo records and staff availability."
        )

    if question_lower in ["help", "what can you do"]:
        return (
            "I can search uploaded hospital guides and help staff register or find demo patient records "
            "and check doctor availability. Use fictional information in this educational prototype. "
            "I do not make diagnoses or treatment decisions."
        )

    # 2. Check whether a document is available
    if index is None:
        return "I can help with hospital greetings and demo records now. Upload a hospital guide to ask document-based questions."

    # 3. Quiz generation
    if "quiz" in question_lower or "test me" in question_lower:
        return generate_quiz(index, question)

    # 4. Progress tracking
    if "progress" in question_lower or "score" in question_lower:
        return str(get_progress())

    # 5. Document summarization
    if any(phrase in question_lower for phrase in ["short note", "short notes", "study note", "study notes", "revision notes"]):
        return summarize_pdf(index, short=True)

    if any(word in question_lower for word in [
        "summarize", "summary", "main points"
    ]):
        return summarize_pdf(index)

    # 6. Checklist generation
    if "checklist" in question_lower or "to-do list" in question_lower:
        return generate_checklist(index, question)

    # 7. Report generation
    if "report" in question_lower:
        return generate_report(index, question)

    # 8. Default document question answering
    return search_pdf(index, question)
