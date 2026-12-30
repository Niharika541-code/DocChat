
import os
from PyPDF2 import PdfReader
from langchain_huggingface import HuggingFaceEmbeddings
from sklearn.metrics.pairwise import cosine_similarity
import requests
import chromadb
import pandas as pd
from flask import Flask, request, jsonify
from flask_cors import CORS
import uuid
import hashlib
import secrets
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from mysql.connector import pooling

# ---------------- CONFIG ----------------
PDF_FOLDER = "C:/Users/pawan/OneDrive/Desktop/chatbot/sample"
CHUNK_SIZE = 100
CHUNK_OVERLAP = 20
TOP_K = 4
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "mistral"
CHROMA_FOLDER = "./chromadb_store"
COLLECTION_NAME = "pdf_chunks"

# ---------------- MYSQL CONFIG ----------------
DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = "neha@934"
DB_NAME = "docchat"

app = Flask(__name__)

CORS(
    app,
    origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    supports_credentials=True
)

embedding = HuggingFaceEmbeddings(
    model_name='sentence-transformers/all-MiniLM-L6-v2'
)

chroma_client = chromadb.PersistentClient(path=CHROMA_FOLDER)
collection = chroma_client.get_or_create_collection(name=COLLECTION_NAME)

# ---------------- DB CONNECTION POOL ----------------
db_pool = pooling.MySQLConnectionPool(
    pool_name="chatbot_pool",
    pool_size=5,
    host=DB_HOST,
    port=DB_PORT,
    user=DB_USER,
    password=DB_PASSWORD,
    database=DB_NAME
)


def get_conn():
    return db_pool.get_connection()


# Add generated_password column if it does not exist
def ensure_employee_password_column():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("SHOW COLUMNS FROM employees LIKE 'generated_password'")

    if not cur.fetchone():
        cur.execute(
            "ALTER TABLE employees ADD COLUMN generated_password VARCHAR(6) NULL"
        )
        conn.commit()

    cur.close()
    conn.close()


# Generate a unique six-digit numeric password
def generate_unique_six_digit_password(cur):

    for _ in range(100):

        password = f"{secrets.randbelow(1000000):06d}"

        cur.execute(
            "SELECT email FROM employees WHERE generated_password = %s",
            (password,)
        )

        if not cur.fetchone():
            return password

    raise RuntimeError("Could not generate a unique password.")


# Password hashing
def hash_password(password):
    return generate_password_hash(password)


def check_password(password, saved_hash):

    if saved_hash.startswith(("scrypt:", "pbkdf2:")):
        return check_password_hash(saved_hash, password)

    old_hash = hashlib.sha256(password.encode()).hexdigest()
    return saved_hash == old_hash


chunks = []
sources = []
embeddings = []


# ---------------- DOCUMENT PROCESSING ----------------
def extract_text(filepath, filename):

    if filename.lower().endswith(".pdf"):

        reader = PdfReader(filepath)
        text = ""

        for page in reader.pages:
            text += page.extract_text() + "\n"

        return text

    elif filename.lower().endswith((".xlsx", ".xls")):

        df = pd.read_excel(filepath)
        return df.to_string(index=False)

    return ""


def split_into_chunks(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):

    words = text.split()
    chunks = []
    start = 0

    while start < len(words):

        end = start + chunk_size
        chunk = " ".join(words[start:end])

        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


def build_chunks_from_folder(folder_path):

    chunk_id = 0

    for filename in os.listdir(folder_path):

        if filename.lower().endswith((".pdf", ".xlsx", ".xls")):

            filepath = os.path.join(folder_path, filename)
            text = extract_text(filepath, filename)
            file_chunks = split_into_chunks(text)

            for chunk in file_chunks:

                embedding_vector = embedding.embed_query(chunk)

                collection.add(
                    ids=[f"chunk_{chunk_id}"],
                    documents=[chunk],
                    embeddings=[embedding_vector],
                    metadatas=[{"source": filename}]
                )

                chunk_id += 1

            print(f"{filename}: {len(file_chunks)} chunks saved")

    print(f"Total chunks saved: {chunk_id}")


def load_from_chromadb():

    result = collection.get(
        include=["documents", "embeddings", "metadatas"]
    )

    loaded_chunks = result["documents"]
    loaded_sources = [m["source"] for m in result["metadatas"]]
    loaded_embeddings = result["embeddings"]

    return loaded_chunks, loaded_sources, loaded_embeddings


def get_top_chunks(question, k=TOP_K):

    query_embedding = embedding.embed_query(question)

    scores = cosine_similarity(
        [query_embedding], embeddings
    )[0]

    ranked = sorted(
        enumerate(scores),
        key=lambda x: x[1],
        reverse=True
    )[:k]

    return [
        {
            "text": chunks[i],
            "source": sources[i],
            "score": float(s)
        }
        for i, s in ranked
    ]


def ask_ollama(prompt):

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": 300,
                "temperature": 0,
                "top_k": 10,
                "top_p": 0.5
            }
        }
    )

    return response.json()["response"]


# ---------------- RESET ----------------
@app.route("/reset", methods=["POST"])
def reset():
    return jsonify({"success": True})


# ---------------- EMPLOYEE LOGIN ----------------
@app.route("/login", methods=["POST"])
def login():

    data = request.get_json()

    username = data.get("username", "").strip()
    password = data.get("password", "").strip()

    if not username.endswith("@gmail.com"):
        return jsonify({
            "success": False,
            "error": "Only @gmail.com emails are allowed"
        })

    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT password_hash FROM users WHERE email = %s",
        (username,)
    )

    row = cur.fetchone()

    if not row:
        cur.close()
        conn.close()

        return jsonify({
            "success": False,
            "error": "User not found. Contact admin."
        })

    saved_hash = row["password_hash"]

    if not check_password(password, saved_hash):

        cur.close()
        conn.close()

        return jsonify({
            "success": False,
            "error": "Wrong password. Contact admin."
        })

    # Upgrade old SHA-256 hash after successful login
    if not saved_hash.startswith(("scrypt:", "pbkdf2:")):

        cur.execute(
            "UPDATE users SET password_hash = %s WHERE email = %s",
            (hash_password(password), username)
        )

        conn.commit()

    cur.close()
    conn.close()

    return jsonify({
        "success": True,
        "username": username
    })


# ---------------- CHAT / HISTORY ----------------
@app.route("/new_chat", methods=["POST"])
def new_chat():

    data = request.get_json()

    username = data.get("username", "")
    chat_id = str(uuid.uuid4())[:8]

    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO chats (chat_id, email, title) VALUES (%s, %s, %s)",
        (chat_id, username, "New Chat")
    )

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"chat_id": chat_id})


@app.route("/save_message", methods=["POST"])
def save_message():

    data = request.get_json()

    chat_id = data.get("chat_id")
    role = data.get("role")
    text = data.get("text")
    username = data.get("username", "")

    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT title FROM chats WHERE chat_id = %s AND email = %s",
        (chat_id, username)
    )

    chat_row = cur.fetchone()

    if not chat_row:

        cur.close()
        conn.close()

        return jsonify({
            "success": False,
            "error": "chat not found"
        })

    if role == "user" and chat_row["title"] == "New Chat":

        cur.execute(
            "UPDATE chats SET title = %s WHERE chat_id = %s",
            (text[:40], chat_id)
        )

    cur.execute(
        "INSERT INTO messages (chat_id, role, text) VALUES (%s, %s, %s)",
        (chat_id, role, text)
    )

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"success": True})


@app.route("/get_history", methods=["POST"])
def get_history():

    data = request.get_json()
    username = data.get("username", "")

    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT chat_id, title FROM chats WHERE email = %s ORDER BY created_at DESC",
        (username,)
    )

    chat_rows = cur.fetchall()
    result = {}

    for chat in chat_rows:

        cur.execute(
            "SELECT role, text FROM messages WHERE chat_id = %s ORDER BY id ASC",
            (chat["chat_id"],)
        )

        messages = cur.fetchall()

        result[chat["chat_id"]] = {
            "title": chat["title"],
            "messages": messages
        }

    cur.close()
    conn.close()

    return jsonify(result)


@app.route("/get_chat/<chat_id>", methods=["POST"])
def get_chat(chat_id):

    data = request.get_json()
    username = data.get("username", "")

    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT title FROM chats WHERE chat_id = %s AND email = %s",
        (chat_id, username)
    )

    chat_row = cur.fetchone()

    if not chat_row:

        cur.close()
        conn.close()

        return jsonify({"error": "chat not found"})

    cur.execute(
        "SELECT role, text FROM messages WHERE chat_id = %s ORDER BY id ASC",
        (chat_id,)
    )

    messages = cur.fetchall()

    cur.close()
    conn.close()

    return jsonify({
        "title": chat_row["title"],
        "messages": messages
    })


@app.route("/delete_chat/<chat_id>", methods=["POST"])
def delete_chat(chat_id):

    data = request.get_json()
    username = data.get("username", "")

    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM chats WHERE chat_id = %s AND email = %s",
        (chat_id, username)
    )

    deleted = cur.rowcount > 0

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"success": deleted})


@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json()

    question = data.get("question", "")
    chat_id = data.get("chat_id", "")
    username = data.get("username", "")

    top_chunks = get_top_chunks(question)

    context = "\n\n".join(
        f"[From: {c['source']}]\n{c['text']}"
        for c in top_chunks
    )

    prompt = f"""Answer the question using only the context below.
    Keep your answer short and to the point.
    If the answer is not in the context, just say you don't know(In a simple line only).
    Context:{context}
    Question: {question}
    Answer:"""

    answer = ask_ollama(prompt)

    if chat_id and username:

        conn = get_conn()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            "SELECT title FROM chats WHERE chat_id = %s AND email = %s",
            (chat_id, username)
        )

        chat_row = cur.fetchone()

        if chat_row:

            if chat_row["title"] == "New Chat":

                cur.execute(
                    "UPDATE chats SET title = %s WHERE chat_id = %s",
                    (question[:40], chat_id)
                )

            cur.execute(
                "INSERT INTO messages (chat_id, role, text) VALUES (%s, 'user', %s)",
                (chat_id, question)
            )

            cur.execute(
                "INSERT INTO messages (chat_id, role, text) VALUES (%s, 'assistant', %s)",
                (chat_id, answer)
            )

            conn.commit()

        cur.close()
        conn.close()

    return jsonify({
        "answer": answer,
        "sources": top_chunks
    })


# ==============================================
# ADMIN PANEL
# ==============================================

ADMIN_USERNAME = "admin@gmail.com"
ADMIN_PASSWORD = "admin@1234"


@app.route("/admin_login", methods=["POST"])
def admin_login():

    data = request.get_json()

    username = data.get("username", "").strip()
    password = data.get("password", "").strip()

    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        return jsonify({"success": True})

    return jsonify({
        "success": False,
        "error": "Wrong credentials"
    })


# CREATE USER WITH AUTOMATIC PASSWORD
@app.route("/admin_create_user", methods=["POST"])
def admin_create_user():

    data = request.get_json() or {}

    email = data.get("email", "").strip().lower()

    if not email.endswith("@gmail.com"):

        return jsonify({
            "success": False,
            "error": "Only @gmail.com emails allowed"
        }), 400

    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT email FROM users WHERE email = %s",
        (email,)
    )

    if cur.fetchone():

        cur.close()
        conn.close()

        return jsonify({
            "success": False,
            "error": "User already exists"
        }), 409

    password = generate_unique_six_digit_password(cur)

    cur.execute(
        "INSERT INTO users (email, password_hash) VALUES (%s, %s)",
        (email, hash_password(password))
    )

    cur.execute(
        "INSERT INTO employees (email, created_at, generated_password) VALUES (%s, NOW(), %s)",
        (email, password)
    )

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({
        "success": True,
        "password": password
    })


# RESET PASSWORD
@app.route("/admin_change_password", methods=["POST"])
def admin_change_password():

    data = request.get_json() or {}

    email = data.get("email", "").strip().lower()

    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT email FROM users WHERE email = %s",
        (email,)
    )

    if not cur.fetchone():

        cur.close()
        conn.close()

        return jsonify({
            "success": False,
            "error": "User not found"
        }), 404

    password = generate_unique_six_digit_password(cur)

    cur.execute(
        "UPDATE users SET password_hash = %s WHERE email = %s",
        (hash_password(password), email)
    )

    cur.execute(
        "UPDATE employees SET last_reset_at = NOW(), generated_password = %s WHERE email = %s",
        (password, email)
    )

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({
        "success": True,
        "password": password
    })


# DELETE USER
@app.route("/admin_delete_user", methods=["POST"])
def admin_delete_user():

    data = request.get_json()
    email = data.get("email", "").strip().lower()

    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM users WHERE email = %s",
        (email,)
    )

    deleted = cur.rowcount > 0

    conn.commit()
    cur.close()
    conn.close()

    if not deleted:

        return jsonify({
            "success": False,
            "error": "User not found"
        })

    return jsonify({"success": True})


# SHOW EMPLOYEES INCLUDING GENERATED PASSWORD
@app.route("/admin_list_users", methods=["GET"])
def admin_list_users():

    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT
            e.email,
            e.created_at,
            e.last_reset_at,
            e.generated_password
        FROM employees e
        JOIN users u ON e.email = u.email
    """)

    rows = cur.fetchall()

    cur.close()
    conn.close()

    return jsonify({"employees": rows})


# ---------------- MAIN ----------------
if __name__ == "__main__":

    ensure_employee_password_column()

    print("Loading PDFs and creating embeddings...")

    if collection.count() == 0:
        build_chunks_from_folder(PDF_FOLDER)

    chunks, sources, embeddings = load_from_chromadb()

    print(f"Total chunks embedded: {len(chunks)}")
    print("Starting Flask server on http://localhost:8000")

    app.run(port=8000, debug=False)
