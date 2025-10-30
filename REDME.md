# AREN — Autonomous AI Companion

## 🔹 Project Description

AREN is an autonomous AI companion that works offline and can engage in natural dialogue with the user. Currently, the project uses a temporary HybridLLM engine (DeepSeek API) instead of a local model to test the dialogue logic and framework.

AREN is designed for:

- Natural language conversation
- Emotion analysis of the user
- Future integration with Google Gemini API for information search

---

## 🔹 Current Progress

### Done:

- CLI interface implemented for interaction
- HybridLLM (DeepSeek API) integration for response generation
- Short-term and long-term memory handling via JSON, SQLite, and FAISS
- User name and language detection
- Emotion module (EmotionEngine)
- Context-aware dialogue support
- Placeholder for future Google Gemini search API
- Detailed prompt and debug logging during response generation
- README with instructions for local development

### Not Done:

- Full local model integration
- Full Google Gemini API integration
- Automatic model switching depending on context and load
- Multimodal input support (audio, images)
- GUI/Frontend (currently CLI only)

---

## 🔹 Project Structure
