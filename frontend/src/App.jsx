
import { useState, useEffect, useRef } from "react";
import "./App.css";

function formatMessage(text) {
  if (!text) return null;

  return text.split("\n").map((line, index) => {
    const trimmed = line.trim();

    if (!trimmed) {
      return <div key={index} className="answer-spacer" />;
    }

    if (/^#{1,3}\s/.test(trimmed)) {
      return (
        <h3 key={index} className="answer-heading">
          {trimmed.replace(/^#{1,3}\s/, "")}
        </h3>
      );
    }

    if (/^[-*•]\s/.test(trimmed)) {
      return (
        <div key={index} className="answer-bullet">
          <span>•</span>
          <span>{trimmed.replace(/^[-*•]\s/, "")}</span>
        </div>
      );
    }

    if (/^\d+[.)]\s/.test(trimmed)) {
      return (
        <p key={index} className="answer-paragraph">
          {trimmed}
        </p>
      );
    }

    return (
      <p key={index} className="answer-paragraph">
        {trimmed}
      </p>
    );
  });
}

function App() {
  const [question, setQuestion] = useState("");
  const [file, setFile] = useState(null);
  const [uploadedFile, setUploadedFile] = useState("");
  const [uploading, setUploading] = useState(false);
  const [loadingDemoGuide, setLoadingDemoGuide] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState("");
  const [workspaceMode, setWorkspaceMode] = useState("patient");
  const [doctors, setDoctors] = useState([]);
  const [patientForm, setPatientForm] = useState({ full_name: "", age: "", department: "", visit_reason: "" });
  const [lookupId, setLookupId] = useState("");
  const [patientResult, setPatientResult] = useState(null);
  const [hospitalStatus, setHospitalStatus] = useState("");

  const [messages, setMessages] = useState([]);
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);
  const recognitionRef = useRef(null);
  const voiceTranscriptRef = useRef("");

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading]);

  const refreshHospitalData = async () => {
    try {
      const doctorResponse = await fetch("http://127.0.0.1:5000/api/doctors");
      const doctorData = await doctorResponse.json();
      setDoctors(doctorData.doctors || []);
    } catch {
      setHospitalStatus("Hospital demo records are unavailable. Check that the backend is running.");
    }
  };

  useEffect(() => { refreshHospitalData(); }, []);

  const registerPatient = async (event) => {
    event.preventDefault();
    setHospitalStatus("");
    try {
      const response = await fetch("http://127.0.0.1:5000/api/patients", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...patientForm, age: Number(patientForm.age) })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Could not register patient.");
      setPatientForm({ full_name: "", age: "", department: "", visit_reason: "" });
      setPatientResult(data.patient);
      setHospitalStatus(`Patient registered. Record number: ${data.patient.id}`);
      refreshHospitalData();
    } catch (error) { setHospitalStatus(error.message); }
  };

  const lookupPatient = async (event) => {
    event.preventDefault();
    setPatientResult(null);
    try {
      const response = await fetch(`http://127.0.0.1:5000/api/patients/${encodeURIComponent(lookupId)}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Patient lookup failed.");
      setPatientResult(data.patient);
      setHospitalStatus("");
    } catch (error) { setHospitalStatus(error.message); }
  };

  const updateDoctorAvailability = async (doctorId, availability) => {
    try {
      const response = await fetch(`http://127.0.0.1:5000/api/doctors/${doctorId}/availability`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ availability })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Could not update availability.");
      refreshHospitalData();
    } catch (error) { setHospitalStatus(error.message); }
  };

  const sendQuestion = async (e, suggestedQuestion) => {
    if (e) e.preventDefault();

    const userQuestion = (suggestedQuestion || question).trim();

    if (!userQuestion || loading) return;

    setMessages((prev) => [
      ...prev,
      { role: "user", text: userQuestion }
    ]);

    setQuestion("");
    setLoading(true);

    try {
      const response = await fetch(
        "http://127.0.0.1:5000/api/chat",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            question: userQuestion
          })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Something went wrong.");
      }

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: data.answer || "I couldn't generate an answer."
        }
      ]);
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: `I couldn't process your question: ${error.message}`
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const startVoiceInput = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setVoiceStatus("Voice input is not supported by this browser. You can still type your question.");
      return;
    }
    const recognition = new SpeechRecognition();
    recognitionRef.current = recognition;
    voiceTranscriptRef.current = "";
    recognition.lang = navigator.language || "en-US";
    recognition.interimResults = true;
    recognition.continuous = true;
    recognition.maxAlternatives = 1;
    recognition.onstart = () => { setListening(true); setVoiceStatus("Listening… speak now."); };
    recognition.onresult = (event) => {
      voiceTranscriptRef.current = Array.from(event.results)
        .map((result) => result[0].transcript)
        .join(" ").trim();
      setQuestion(voiceTranscriptRef.current);
    };
    recognition.onerror = (event) => {
      setVoiceStatus(event.error === "not-allowed"
        ? "Microphone access is blocked. Allow microphone access in your browser settings."
        : "I couldn't hear that clearly. Please try again or type your question.");
      setListening(false);
    };
    recognition.onend = () => {
      setListening(false);
      const transcript = voiceTranscriptRef.current.trim();
      if (transcript) {
        setQuestion(transcript);
        setVoiceStatus(`Heard: ${transcript}`);
        sendQuestion(null, transcript);
      }
      recognitionRef.current = null;
    };
    recognition.start();
  };

  const stopVoiceInput = () => recognitionRef.current?.stop();

  const uploadPDF = async (e) => {
    e.preventDefault();

    if (!file || uploading) return;

    const formData = new FormData();
    formData.append("file", file);

    setUploading(true);
    setUploadMessage("");

    try {
      const response = await fetch(
        "http://127.0.0.1:5000/api/upload",
        {
          method: "POST",
          body: formData
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Upload failed.");
      }

      setUploadedFile(file.name);
      setUploadMessage("Your document is ready.");

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: `Your document "${file.name}" has been uploaded successfully. You can now ask me questions about its contents.`
        }
      ]);

      setFile(null);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    } catch (error) {
      setUploadMessage(error.message);
    } finally {
      setUploading(false);
    }
  };

  const loadDemoGuide = async () => {
    setLoadingDemoGuide(true);
    setUploadMessage("");
    try {
      const response = await fetch("http://127.0.0.1:5000/api/demo-guide", { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Could not load the sample guide.");
      setUploadedFile(data.filename);
      setUploadMessage("Fictional demo guide is ready for questions.");
    } catch (error) {
      setUploadMessage(error.message);
    } finally {
      setLoadingDemoGuide(false);
    }
  };

  const suggestions = [
    "Where is the Main Registration Desk?",
    "What should I bring to register?",
    "What are the hospital visiting hours?",
    "Where is General Medicine?"
  ];

  return (
    <div className="app">

      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-icon">✦</div>
          <div>
            <h2>NEXUS CARE</h2>
            <p>Hospital information assistant</p>
          </div>
        </div>

        <div className="mode-switch">
          <span>Choose demo view</span>
          <div>
            <button type="button" className={workspaceMode === "patient" ? "active" : ""} onClick={() => { setWorkspaceMode("patient"); setPatientResult(null); setHospitalStatus(""); }}>Patient</button>
            <button type="button" className={workspaceMode === "staff" ? "active" : ""} onClick={() => { setWorkspaceMode("staff"); setPatientResult(null); setHospitalStatus(""); }}>Hospital staff</button>
          </div>
        </div>

        <div className="sidebar-section">
          <h3>HOSPITAL INFORMATION</h3>
          <p className="demo-notice">Nexus City Community Hospital is a fictional classroom demo. Ask about locations, doctors, visiting, or general wellness.</p>

          <details className="hospital-guide-preview">
            <summary>View hospital and doctor information</summary>
            <p><strong>Registration:</strong> Ground floor, beside the east entrance. Monday–Friday, 8:00 AM–5:00 PM. Fictional appointment number: 555-0100.</p>
            <p><strong>General Medicine:</strong> Second floor, Room 201.</p>
            <p><strong>Pediatrics:</strong> Third floor, Room 310.</p>
            <p><strong>Cardiology:</strong> Second floor, Room 220.</p>
            <p><strong>Laboratory:</strong> Basement, Room L01.</p>
            <p><strong>Pharmacy:</strong> Ground floor, Room 08.</p>
            <p><strong>Medical Imaging:</strong> Ground floor, Room 12.</p>
            <p><strong>Doctors:</strong> Dr. Amina Hassan (General Medicine, sample Available); Dr. Daniel Bekele (Pediatrics, sample Available); Dr. Sara Tadesse (Cardiology, sample Unavailable).</p>
            <p><strong>Visiting:</strong> Daily, 10:00 AM–12:00 PM and 3:00 PM–5:00 PM.</p>
            <p><strong>Access:</strong> Step-free ramp at the east entrance; visitor parking in the north lot.</p>
            <p><strong>General wellness:</strong> Ask qualified hospital staff about checkups, vaccinations, nutrition, activity, sleep, and stress support.</p>
            <p className="demo-notice">All details and doctor records are fictional demo information. Confirm availability with hospital staff.</p>
          </details>

          <h3>UPLOAD A HOSPITAL GUIDE</h3>

          <form onSubmit={uploadPDF} className="upload-form">
            <label htmlFor="pdf-file" className="upload-area">
              <span className="upload-icon">↑</span>
              <strong>Upload a hospital guide</strong>
              <small>Choose a PDF policy or service guide</small>
            </label>

            <input
              ref={fileInputRef}
              id="pdf-file"
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => {
                setFile(e.target.files[0] || null);
                setUploadMessage("");
              }}
            />

            {file && (
              <p className="selected-file">
                Selected: {file.name}
              </p>
            )}

            <button
              type="submit"
              disabled={!file || uploading}
              className="upload-button"
            >
              {uploading ? "Processing guide..." : "Upload hospital guide"}
            </button>

            {uploadMessage && (
              <p className="upload-status">{uploadMessage}</p>
            )}
          </form>

          <button type="button" className="demo-guide-button" onClick={loadDemoGuide} disabled={uploading || loadingDemoGuide}>
            {loadingDemoGuide ? "Loading sample guide..." : "Load fictional demo guide"}
          </button>

          {uploadedFile && (
            <div className="document-card">
              <span>📄</span>
              <div>
                <strong>Active document</strong>
                <p>{uploadedFile}</p>
              </div>
            </div>
          )}
        </div>

        <section className="hospital-panel">
          <h3>{workspaceMode === "staff" ? "STAFF: DEMO PATIENT REGISTRATION" : "PATIENT: YOUR DEMO RECORD"}</h3>
          <p className="demo-notice">Fictional classroom data only. The demo does not verify identity.</p>
          {workspaceMode === "staff" && <form className="hospital-form" onSubmit={registerPatient}>
            <input aria-label="Patient full name" placeholder="Patient full name" required maxLength="120" value={patientForm.full_name} onChange={(e) => setPatientForm({ ...patientForm, full_name: e.target.value })} />
            <input aria-label="Patient age" placeholder="Age" type="number" min="0" max="125" required value={patientForm.age} onChange={(e) => setPatientForm({ ...patientForm, age: e.target.value })} />
            <input aria-label="Department" placeholder="Department" required maxLength="100" value={patientForm.department} onChange={(e) => setPatientForm({ ...patientForm, department: e.target.value })} />
            <input aria-label="Visit reason" placeholder="Visit reason (demo)" required maxLength="500" value={patientForm.visit_reason} onChange={(e) => setPatientForm({ ...patientForm, visit_reason: e.target.value })} />
            <button type="submit" className="upload-button">Register patient</button>
          </form>}
          <form className="patient-lookup" onSubmit={lookupPatient}>
            <input aria-label="Patient record number" type="number" min="1" placeholder={workspaceMode === "staff" ? "Find record number" : "Your record number"} required value={lookupId} onChange={(e) => setLookupId(e.target.value)} />
            <button type="submit">Find</button>
          </form>
          {patientResult && <div className="patient-result"><strong>Record #{patientResult.id}: {patientResult.full_name}</strong><span>Age {patientResult.age} · {patientResult.department}</span><span>Visit reason: {patientResult.visit_reason}</span></div>}
          <h4>Doctor availability</h4>
          {doctors.map((doctor) => <div className="doctor-row" key={doctor.id}><span>{doctor.full_name}<small>{doctor.department}</small></span>{workspaceMode === "staff" ? <select aria-label={`${doctor.full_name} availability`} value={doctor.availability} onChange={(e) => updateDoctorAvailability(doctor.id, e.target.value)}><option>Available</option><option>Unavailable</option></select> : <strong className="doctor-status">{doctor.availability}</strong>}</div>)}
          {hospitalStatus && <p className="hospital-status">{hospitalStatus}</p>}
        </section>

        <div className="sidebar-tip">
          <strong>About NEXUS CARE</strong>
          <p>Patients ask questions and check sample information. Hospital staff set up guides and maintain demo records.</p>
        </div>

        <div className="sidebar-footer">
          <span className="status-dot"></span>
          Document intelligence workspace
        </div>
      </aside>

      <main className="main-area">

        <header className="chat-header">
          <div>
            <h1>NEXUS CARE</h1>
            <p>Hospital information and records demo</p>
          </div>

          <span className="online-status">● System online</span>
        </header>

        <section className="chat-container">

          <div className="messages">

            {messages.length === 0 && (
              <div className="welcome-screen">
                <div className="welcome-icon">✦</div>

                <p className="welcome-label">
                  HOSPITAL INFORMATION ASSISTANT
                </p>

                <h2>
                  Welcome to <span>NEXUS CARE</span>
                </h2>

                <p className="welcome-description">
                  {workspaceMode === "patient"
                    ? "Ask where to go, what to bring, or check your demo record. Answers use the hospital guide loaded by staff."
                    : "Upload the hospital guide, register fictional patients, and update the sample doctor availability list."}
                </p>

                <div className="suggestion-section">
                  <h3>What would you like to explore?</h3>

                  <div className="suggestion-grid">
                    {suggestions.map((item, index) => (
                      <button
                        key={index}
                        className="suggestion-card"
                        onClick={() => sendQuestion(null, item)}
                      >
                        <span>✧</span>
                        {item}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {messages.map((message, index) => (
              <div
                key={index}
                className={`message-row ${message.role}`}
              >
                {message.role === "assistant" && (
                  <div className="avatar">✦</div>
                )}

                <div className={`message ${message.role}`}>
                  {message.role === "assistant"
                    ? formatMessage(message.text)
                    : message.text}
                </div>
              </div>
            ))}

            {loading && (
              <div className="message-row assistant">
                <div className="avatar">✦</div>

                <div className="message assistant typing-message">
                  <span className="typing-dots">
                    <i></i>
                    <i></i>
                    <i></i>
                  </span>
                  Checking hospital information...
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          <form onSubmit={sendQuestion} className="chat-form">
            <input
              type="text"
              placeholder="Ask about hospital guides or services..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />

            <button type="button" className="voice-button" onClick={listening ? stopVoiceInput : startVoiceInput} disabled={loading} aria-label={listening ? "Stop voice input" : "Ask by voice"}>
              {listening ? "Stop listening" : "🎙 Speak"}
            </button>

            <button type="submit" disabled={loading || !question.trim()}>
              {loading ? "..." : "Send ↑"}
            </button>
          </form>

          {voiceStatus && <p className="chat-note">{voiceStatus}</p>}

          <p className="chat-note">
            NEXUS CARE • Hospital information assistant. Not for clinical decisions.
          </p>

        </section>
      </main>
    </div>
  );
}

export default App;
