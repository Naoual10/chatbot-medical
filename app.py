# app.py → FINAL VERSION : LOGIN + HISTORIQUE + SIDEBAR + GROQ + PINECONE (100% fonctionnel)

from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from src.helper import download_hugging_face_embeddings
from langchain_pinecone import PineconeVectorStore
from langchain_openai import ChatOpenAI
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate
from src.prompt import system_prompt
from dotenv import load_dotenv
import os
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = "super_secure_medical_key_2025"

# ====================== LOGIN ======================
USERNAME = "doctor"
PASSWORD = "medical2025"

# ====================== CHATBOT SETUP ======================
load_dotenv()

embeddings = download_hugging_face_embeddings()
vectorstore = PineconeVectorStore.from_existing_index("medical-chatboot", embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k": 4})

llm = ChatOpenAI(
    model="llama-3.3-70b-versatile",
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
    temperature=0.1,
    max_tokens=1500
)

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "{input}"),
])

question_answer_chain = create_stuff_documents_chain(llm, prompt)
rag_chain = create_retrieval_chain(retriever, question_answer_chain)

# ====================== HISTORY PERSISTENT ======================
HISTORY_FILE = "chat_history.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_history():
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

history = load_history()
current_chat_id = len(history) - 1 if history else None

# ====================== LOGIN SYSTEM ======================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == USERNAME and request.form["password"] == PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("index"))
        return render_template("login.html", error="Invalid username or password")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("logged_in", None)
    return redirect(url_for("login"))

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

# ====================== PROTECTED ROUTES ======================
@app.route("/")
@login_required
def index():
    return render_template("chat.html")

@app.route("/history")
@login_required
def get_history():
    return jsonify(history)

@app.route("/current_chat")
@login_required
def get_current():
    global current_chat_id
    if current_chat_id is None or current_chat_id >= len(history):
        current_chat_id = len(history) - 1 if history else None
    if current_chat_id is not None:
        return jsonify({"id": current_chat_id, "messages": history[current_chat_id]["messages"]})
    return jsonify({"id": None, "messages": []})

@app.route("/load_chat/<int:chat_id>")
@login_required
def load_chat(chat_id):
    global current_chat_id
    if 0 <= chat_id < len(history):
        current_chat_id = chat_id
        return jsonify({"id": chat_id, "messages": history[chat_id]["messages"]})
    return jsonify({"id": None, "messages": []})

@app.route("/get", methods=["POST"])
@login_required
def chat():
    global current_chat_id
    user_input = request.form.get("msg", "").strip()
    if not user_input:
        return "Please ask a question"

    if current_chat_id is None or current_chat_id >= len(history):
        current_chat_id = len(history)
        history.append({
            "id": current_chat_id,
            "title": user_input[:40] + ("..." if len(user_input) > 40 else ""),
            "timestamp": datetime.now().isoformat(),
            "messages": []
        })

    history[current_chat_id]["messages"].append({"role": "user", "content": user_input})

    try:
        result = rag_chain.invoke({"input": user_input})
        answer = result["answer"]
        history[current_chat_id]["messages"].append({"role": "bot", "content": answer})
        save_history()
        return answer
    except Exception as e:
        print("Error:", e)
        return "Server error. Please try again."

@app.route("/new_chat", methods=["POST"])
@login_required
def new_chat():
    global current_chat_id
    current_chat_id = len(history)
    return "OK"

@app.route("/delete_chat/<int:chat_id>", methods=["POST"])
@login_required
def delete_chat(chat_id):
    global current_chat_id
    if 0 <= chat_id < len(history):
        del history[chat_id]
        for i, chat in enumerate(history):
            chat["id"] = i
        if current_chat_id == chat_id or current_chat_id >= len(history):
            current_chat_id = len(history) - 1 if history else None
        save_history()
        return "OK"
    return "ERROR", 404

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=False)