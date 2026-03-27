# 🗺️ LocalMind Atlas (With Langchain)

A Privacy-First, Offline GenAI Knowledge Assistant

## 🚀 Overview
LocalMind Atlas lets you chat with your own PDFs using local LLMs (Ollama), FAISS vector search, and optional web search.

## ✨ Features
- 🔐 100% Offline AI (Privacy First)
- 📁 Upload & Chat with PDFs
- 🧠 Ollama (LLaMA 3.2:latest)
- ⚡ FAISS Vector Search
- 🗂️ SQLite Metadata
- 🌐 Optional Web Search (DuckDuckGo + Wikipedia)
- 🔑 Email OTP Login (SMTP)

## 🧠 How It Works
1. Upload PDF
2. Text extraction
3. Chunking
4. Embeddings
5. FAISS storage
6. Ask questions

## 🛠️ Tech Stack
- Streamlit
- LangChain
- Ollama
- FAISS
- SQLite

## ⚙️ Setup
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
## 🔐 Environment Variables (.env)

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password
SMTP_FROM=your_email@gmail.com

OLLAMA_MODEL=llama3.2
EMBED_MODEL=mxbai-embed-large
```

## 📌 Notes
- Requires Ollama running locally
- Use Gmail App Password for SMTP

## 🖥️ Screenshots

### 🔐 Login & Profile
![Login](assets/02-login-profile.png)


### 🌐 General Chat
![General Chat](assets/01-general-chat.png)

### 📁 PDF Upload
![Upload](assets/03-pdf-upload.png)

## 👨‍💻 Author

**Ashutosh Sabnis**  
Computer Engineering (Data Science Honors)

---

## ⭐ If you like this project

Give it a ⭐ on GitHub!
