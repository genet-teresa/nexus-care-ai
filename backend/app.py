
import os
from uuid import uuid4

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.utils import secure_filename

from llama_index.core import (
    Settings,
    SimpleDirectoryReader,
    VectorStoreIndex
)
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

from agent import run_agent
import hospital_data


# ----------------------------------
# NEXUS AI CONFIGURATION
# ----------------------------------

app = Flask(__name__)
CORS(app)
hospital_data.initialize()

UPLOAD_FOLDER = os.path.join(
    os.path.dirname(__file__), "uploads"
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"pdf", "txt"}
DEMO_GUIDE_PATH = os.path.join(os.path.dirname(__file__), "demo_hospital_guide.txt")

# Shared document index
index = None


def build_hospital_index():
    global index
    documents = SimpleDirectoryReader(input_files=[DEMO_GUIDE_PATH]).load_data()
    if not documents:
        raise ValueError("The demo hospital guide contains no readable text.")
    doctors = hospital_data.list_doctors()
    doctor_directory = "\n\nDOCTOR DIRECTORY (fictional demo records; availability may change):\n" + "\n".join(
        f"{doctor['full_name']} — {doctor['department']} — {doctor['availability']}"
        for doctor in doctors
    )
    for document in documents:
        document.metadata["file_name"] = "demo_hospital_guide.txt"
        document.set_content(document.get_content() + doctor_directory)
    index = VectorStoreIndex.from_documents(documents)


# ----------------------------------
# LOCAL AI MODEL
# ----------------------------------

llm = Ollama(
    model="qwen2.5:3b",
    request_timeout=120.0
)

Settings.llm = llm

embed_model = HuggingFaceEmbedding(
    model_name="BAAI/bge-small-en-v1.5"
)

Settings.embed_model = embed_model

build_hospital_index()


# ----------------------------------
# HOME ROUTE
# ----------------------------------

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Welcome to NEXUS Hospital Assistant (educational demo)",
        "status": "running"
    }), 200


@app.route("/api/patients", methods=["POST"])
def patients():
    data = request.get_json(silent=True) or {}
    name = data.get("full_name", "").strip() if isinstance(data.get("full_name", ""), str) else ""
    department = data.get("department", "").strip() if isinstance(data.get("department", ""), str) else ""
    reason = data.get("visit_reason", "").strip() if isinstance(data.get("visit_reason", ""), str) else ""
    age = data.get("age")
    if not name or len(name) > 120 or not department or len(department) > 100 or not reason or len(reason) > 500:
        return jsonify({"error": "Provide a name, department, and visit reason using the available field limits."}), 400
    if not isinstance(age, int) or isinstance(age, bool) or not 0 <= age <= 125:
        return jsonify({"error": "Age must be a whole number from 0 to 125."}), 400
    patient = hospital_data.register_patient(name, age, department, reason)
    return jsonify({"patient": patient}), 201


@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def patient_detail(patient_id):
    patient = hospital_data.get_patient(patient_id)
    if not patient:
        return jsonify({"error": "No patient was found with that record number."}), 404
    return jsonify({"patient": patient}), 200


@app.route("/api/doctors", methods=["GET"])
def doctors():
    return jsonify({"doctors": hospital_data.list_doctors()}), 200


@app.route("/api/doctors/<int:doctor_id>/availability", methods=["PATCH"])
def doctor_availability(doctor_id):
    data = request.get_json(silent=True) or {}
    availability = data.get("availability")
    if availability not in ("Available", "Unavailable"):
        return jsonify({"error": "Availability must be Available or Unavailable."}), 400
    doctor = hospital_data.set_doctor_availability(doctor_id, availability)
    if not doctor:
        return jsonify({"error": "Doctor record not found."}), 404
    return jsonify({"doctor": doctor}), 200


@app.route("/api/demo-guide", methods=["POST"])
def load_demo_guide():
    """Load the fictional guide used for a consistent classroom demonstration."""
    global index
    try:
        build_hospital_index()
        return jsonify({
            "message": "Fictional demo hospital guide loaded.",
            "filename": "demo_hospital_guide.txt",
            "pages": 1,
        }), 200
    except Exception:
        app.logger.exception("Demo hospital guide load failed")
        return jsonify({"error": "The demo guide could not be loaded."}), 500


# ----------------------------------
# FILE UPLOAD ROUTE
# ----------------------------------

@app.route("/api/upload", methods=["POST"])
def upload_document():

    global index

    if "file" not in request.files:
        return jsonify({
            "error": "No file was provided."
        }), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({
            "error": "Please select a file."
        }), 400

    filename = secure_filename(file.filename)

    extension = (
        filename.rsplit(".", 1)[-1].lower()
        if "." in filename else ""
    )

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "error": "Only PDF and TXT files are allowed."
        }), 400

    unique_name = f"{uuid4().hex}_{filename}"
    file_path = os.path.join(UPLOAD_FOLDER, unique_name)

    try:
        file.save(file_path)

        documents = SimpleDirectoryReader(
            input_files=[file_path]
        ).load_data()

        if not documents:
            return jsonify({
                "error": "No readable content was found in the file."
            }), 400

        for document in documents:
            document.metadata["file_name"] = filename

        # Create the document index
        new_index = VectorStoreIndex.from_documents(documents)

        # Update the shared index only after successful processing
        index = new_index

        return jsonify({
            "message": "Document uploaded successfully!",
            "filename": filename,
            "pages": len(documents)
        }), 200

    except Exception as e:
        app.logger.exception("Document upload failed")

        return jsonify({
            "error": "The document could not be processed. Please try another file."
        }), 500


# ----------------------------------
# CHAT ROUTE
# ----------------------------------

@app.route("/api/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}

    question = data.get("question", "")

    if not isinstance(question, str) or not question.strip():
        return jsonify({
            "error": "Please provide a valid question."
        }), 400

    try:
        normalized_question = question.strip().lower()
        if any(phrase in normalized_question for phrase in (
            "how many patients", "patient count", "number of patients", "patients registered",
            "patients have registered", "registered patients", "how many patient",
        )):
            count = hospital_data.count_patients()
            answer = f"There {'is' if count == 1 else 'are'} {count} fictional demo patient{'s' if count != 1 else ''} currently registered."
            return jsonify({"question": question.strip(), "answer": answer}), 200

        current_doctors = hospital_data.list_doctors()
        doctor_terms = ("doctor", "physician", "cardiologist", "pediatrician")
        doctor_questions = ("available", "availability", "on duty", "working today", "who", "name", "names", "list", "department", "specialty")
        if any(word in normalized_question for word in doctor_terms) and any(
            word in normalized_question for word in doctor_questions
        ):
            matching_doctors = [
                doctor for doctor in current_doctors
                if doctor["full_name"].lower() in normalized_question
            ]
            relevant_doctors = matching_doctors or current_doctors
            if not relevant_doctors:
                answer = "No doctor information is recorded in this demo. Please check with hospital staff."
            else:
                answer = "Fictional demo doctor information (confirm current details with hospital staff):\n" + "\n".join(
                    f"- {doctor['full_name']} — {doctor['department']}: {doctor['availability']}"
                    for doctor in relevant_doctors
                )
            return jsonify({"question": question.strip(), "answer": answer}), 200

        # Let the agent handle greetings before checking the index
        answer = run_agent(index, question.strip())

        return jsonify({
            "question": question.strip(),
            "answer": str(answer)
        }), 200

    except Exception:
        app.logger.exception("Chat request failed")

        return jsonify({
            "error": "Something went wrong while generating your answer. Please try again."
        }), 500


# ----------------------------------
# START FLASK SERVER
# ----------------------------------

if __name__ == "__main__":
    app.run(debug=True, port=5000)
