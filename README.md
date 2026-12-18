# NEXUS CARE

NEXUS CARE is a classroom hospital-information assistant prototype. It combines a local RAG chatbot for uploaded hospital guides with a demo patient registry and sample doctor availability board.

## Start the project

1. Start Ollama and make sure `qwen2.5:3b` is available.
2. In one terminal, start the backend from `backend/` with the Python environment used for this project: `python app.py`.
3. In another terminal, start the frontend from `frontend/`: `npm run dev`.
4. In the website, choose **Load fictional demo guide** to load repeatable sample content, or upload a hospital guide. Ask questions about information the guide contains and check the citations in answers.
5. Use the hospital demo records panel to register a fictional patient, look up a record number, and change sample doctor availability.

The evaluation set, scoring rubric, and repeatable question runner are in [`evaluation/README.md`](evaluation/README.md). The test guide and records are invented for demonstrations. Do not use real patient data or use this prototype for clinical decisions; it has no authentication or production security controls.
