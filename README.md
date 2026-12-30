
# DocChat 📄🤖

**An AI-Powered Document Chatbot**

DocChat is an intelligent document-based chatbot that allows users to interact with pre-uploaded PDF documents and get relevant answers to their questions using Large Language Models (LLMs) and Retrieval-Augmented Generation (RAG).

Instead of manually searching through lengthy documents, users can simply ask questions and receive context-based responses.

---

## 🚀 Features

- **User Authentication:** Secure login system for registered users.
- **Admin Dashboard:** Admin can manage employee accounts.
- **Employee Management:** Create employee accounts and manage passwords.
- **Automatic Password Generation:** Generate unique six-digit passwords for employees.
- **PDF-Based Question Answering:** Ask questions about pre-uploaded PDF documents.
- **RAG Architecture:** Retrieves relevant document information before generating answers.
- **Semantic Search:** Uses vector embeddings to find relevant document content.
- **Chat History:** Maintains previous conversations.
- **Local LLM Integration:** Uses Ollama with the Mistral model.

---

## 📂 Document Management

- Currently supports **PDF documents**.
- Documents must be placed in the `sample` folder before using the chatbot.
- Documents are processed by the backend to extract text and generate embeddings.
- Direct PDF uploading through the chat interface is not currently supported.

---

## 🛠️ Technologies Used

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Database | MySQL |
| Large Language Model | Ollama - Mistral |
| Embedding Model | Sentence Transformers |
| Embedding Model Name | all-MiniLM-L6-v2 |
| Vector Database | ChromaDB |
| Document Processing | PyPDF2 |

---

## 📁 Project Structure

```text
DocChat/
│
├── chatbot.py
├── index.html
├── style.css
├── app.js
│
├── admin.html
├── admin.css
├── admin.js
│
├── logo.png
├── background.png
│
├── sample/
│   └── PDF documents
│
├── chromadb_store/
│
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
```

### 2. Navigate to the Project Directory

```bash
cd DocChat
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Ollama

Download and install Ollama from:

https://ollama.com/

Pull the Mistral model:

```bash
ollama pull mistral
```

Make sure Ollama is running before starting the chatbot.

### 5. Configure MySQL

- Install and start MySQL.
- Create the required database named `docchat`.
- Configure your database connection settings locally.
- Ensure the required application tables are available.

**Note:** Never upload database passwords or admin credentials to GitHub.

### 6. Add PDF Documents

Place the PDF documents you want the chatbot to access inside the `sample` folder.

### 7. Run the Backend

Open a terminal in the project directory:

```bash
python chatbot.py
```

The Flask backend runs at:

```text
http://localhost:8000
```

### 8. Run the Frontend

Open another terminal in the same project directory:

```bash
python -m http.server 5500
```

Open the application in your browser:

```text
http://localhost:5500/index.html
```

---

## 🧠 How It Works

DocChat follows a Retrieval-Augmented Generation (RAG) workflow:

1. PDF documents are placed in the predefined document folder.
2. The backend extracts text from the PDF files.
3. Extracted text is divided into smaller chunks.
4. The embedding model converts these chunks into vector representations.
5. ChromaDB stores the embeddings for semantic retrieval.
6. When a user asks a question, relevant document chunks are retrieved.
7. The retrieved context is passed to the Mistral model through Ollama.
8. The chatbot generates an answer based on the available document context.

---

## 🔒 Security

- Database credentials should be configured locally.
- Sensitive information should not be committed to the repository.
- Confidential documents and generated vector database files should remain outside public repositories.

---

## 🔮 Future Improvements

- Support for additional document formats such as DOCX and Excel.
- Direct document uploading through the chat interface.
- Improved document management.
- More advanced conversation and retrieval capabilities.

---

## 👩‍💻 Project

**DocChat — AI-Powered Document Question Answering System**

Built using Python, Flask, MySQL, ChromaDB, and Ollama.
