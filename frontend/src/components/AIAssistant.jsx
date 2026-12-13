import React from "react";
import { useState } from "react";
import { Sparkles, Send } from "lucide-react";
import api from "../api";

const SUGGESTED_QUESTIONS = [
  "Summarize the important patterns in this dataset.",
  "Which columns have missing values and what should I do?",
  "What business insights can be derived from these records?",
];

export default function AIAssistant({ datasetId }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submitQuestion(event) {
    event.preventDefault();
    const trimmed = question.trim();
    if (trimmed.length < 3 || loading) return;

    setLoading(true);
    setError("");
    setAnswer("");
    try {
      const response = await api.post("/ai/ask", {
        question: trimmed,
        dataset_id: datasetId,
      });
      setAnswer(response.data.answer || "The AI provider returned no answer.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to get an AI response.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="section-card ai-assistant">
      <div className="section-heading">
        <div>
          <h3><Sparkles size={18} /> AI Business Insights</h3>
          <p>Ask questions about this dataset using the configured Gemini model.</p>
        </div>
      </div>

      <div className="ai-suggestions">
        {SUGGESTED_QUESTIONS.map((suggestion) => (
          <button
            type="button"
            key={suggestion}
            onClick={() => setQuestion(suggestion)}
            disabled={loading}
          >
            {suggestion}
          </button>
        ))}
      </div>

      <form className="ai-question-form" onSubmit={submitQuestion}>
        <textarea
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask a question about your dataset..."
          rows={3}
          minLength={3}
          maxLength={2000}
          required
        />
        <button className="primary-btn" type="submit" disabled={loading || question.trim().length < 3}>
          <Send size={16} />
          {loading ? "Analyzing..." : "Ask AI"}
        </button>
      </form>

      {error && <p className="message" role="alert">{error}</p>}
      {answer && (
        <div className="ai-answer" aria-live="polite">
          <strong>AI response</strong>
          <p>{answer}</p>
        </div>
      )}
    </section>
  );
}
