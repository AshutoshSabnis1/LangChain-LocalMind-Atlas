import os  # used for folders and file paths
import shutil  # used to delete folders recursively
import sqlite3  # used for SQLite database
from datetime import datetime  # used to store upload time
from functools import lru_cache  # used to cache the Ollama client
from urllib.parse import unquote  # used to clean Wikipedia titles

from PyPDF2 import PdfReader  # used to check if PDF has readable text
from ddgs import DDGS  # current web search package
import wikipedia  # used to fetch Wikipedia summaries

from langchain_community.document_loaders import PyPDFLoader  # used to load PDF pages
from langchain_community.vectorstores import FAISS  # used for vector search
from langchain_text_splitters import RecursiveCharacterTextSplitter  # used to split text into chunks
from langchain_ollama import ChatOllama, OllamaEmbeddings  # local chat and embeddings

import config  # imports app settings


def _safe_name(email):  # make email safe for folder names
    return email.replace("@", "_").replace(".", "_")  # replace unsafe characters


def get_user_upload_dir(email):  # per-user upload folder
    return os.path.join(config.UPLOAD_DIR, _safe_name(email))  # inside uploads folder


def get_user_index_dir(email):  # per-user FAISS folder
    return os.path.join(config.INDEX_DIR, _safe_name(email))  # inside index folder


def init_db():  # create SQLite table if it does not exist
    with sqlite3.connect(config.DB_PATH) as conn:  # open SQLite connection
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT,
                filename TEXT,
                path TEXT,
                uploaded_at TEXT
            )
            """
        )  # end SQL


def save_metadata(email, files):  # save uploaded file details
    now = datetime.now().isoformat(timespec="seconds")  # timestamp
    with sqlite3.connect(config.DB_PATH) as conn:  # open SQLite connection
        for path in files:  # loop through files
            conn.execute(
                "INSERT INTO documents(email, filename, path, uploaded_at) VALUES (?, ?, ?, ?)",
                (email, os.path.basename(path), path, now),  # email, file name, path, time
            )  # end insert


def delete_user_data(email):  # delete stored PDFs, index, and metadata
    upload_dir = get_user_upload_dir(email)  # upload folder
    index_dir = get_user_index_dir(email)  # index folder

    with sqlite3.connect(config.DB_PATH) as conn:  # open SQLite connection
        conn.execute("DELETE FROM documents WHERE email = ?", (email,))  # delete user rows

    if os.path.exists(upload_dir):  # if upload folder exists
        shutil.rmtree(upload_dir)  # delete uploads

    if os.path.exists(index_dir):  # if index folder exists
        shutil.rmtree(index_dir)  # delete index


def is_image_only_pdf(pdf_path):  # check whether a PDF has usable text
    try:  # safe error handling
        reader = PdfReader(pdf_path)  # open the PDF
        text = ""  # store extracted text
        for page in reader.pages:  # loop through pages
            text += page.extract_text() or ""  # add page text if present
        return len(text.strip()) < 50  # image-only if too little text
    except Exception:  # if PDF cannot be read
        return True  # block it


def build_vectorstore(paths):  # build FAISS index from PDFs
    docs = []  # collect all page docs
    for p in paths:  # loop through each PDF
        docs.extend(PyPDFLoader(p).load())  # load pages

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)  # split text
    chunks = splitter.split_documents(docs)  # create chunks

    embeddings = OllamaEmbeddings(model=config.EMBED_MODEL)  # create embedding model
    return FAISS.from_documents(chunks, embeddings)  # build vector store


def save_index(vs, email):  # save FAISS index for one user
    index_dir = get_user_index_dir(email)  # per-user index folder
    os.makedirs(index_dir, exist_ok=True)  # create folder if missing
    vs.save_local(index_dir)  # save index


def load_index(email):  # load FAISS index for one user
    index_dir = get_user_index_dir(email)  # index folder
    index_file = os.path.join(index_dir, "index.faiss")  # FAISS file

    if not os.path.exists(index_file):  # if no index exists
        return None  # nothing to load

    embeddings = OllamaEmbeddings(model=config.EMBED_MODEL)  # recreate embeddings
    return FAISS.load_local(index_dir, embeddings, allow_dangerous_deserialization=True)  # load index


@lru_cache(maxsize=1)  # cache one Ollama client to reduce repeated setup
def get_llm():  # create or reuse a local chat model
    return ChatOllama(model=config.OLLAMA_MODEL, temperature=0.2)  # local model


def web_context(query):  # gather fresh web snippets
    parts = []  # store results

    try:  # safe error handling
        with DDGS() as ddgs:  # search client
            results = list(ddgs.text(query, max_results=5))  # search web

        for r in results:  # loop through search results
            title = r.get("title", "")  # title
            body = r.get("body", "")  # snippet
            href = r.get("href", "")  # link
            parts.append(f"{title}\n{body}\n{href}\n")  # add result

            if "wikipedia.org/wiki/" in href:  # if Wikipedia link found
                try:  # safely fetch summary
                    title_part = unquote(href.split("/wiki/")[-1].split("#")[0]).replace("_", " ")  # page title
                    wiki_sum = wikipedia.summary(title_part, sentences=2, auto_suggest=False, redirect=True)  # summary
                    parts.append(f"Wikipedia: {wiki_sum}\n")  # add summary
                except Exception:  # if summary fails
                    pass  # ignore and continue
    except Exception:  # if web search fails
        pass  # web is optional

    return "\n".join(parts).strip()  # return combined context


def stream_general_answer(query, user_name=""):  # stream normal answers
    llm = get_llm()  # reuse cached local model

    system_prompt = f"""
You are a helpful assistant.

Known user name: {user_name if user_name else "unknown"}.

If the user asks "what is my name", use the known name if available.
If the user says "my name is ...", respond naturally.
"""  # simple memory-like behavior

    for chunk in llm.stream([("system", system_prompt), ("human", query)]):  # stream model output
        text = getattr(chunk, "content", "")  # get chunk text
        if text:  # if any text exists
            yield text  # yield it to Streamlit


def stream_web_answer(query):  # stream answers using only fresh web context
    llm = get_llm()  # reuse cached local model
    web_ctx = web_context(query)  # search the web

    if not web_ctx:  # if nothing found
        yield "I could not find fresh web results for that question."  # safe fallback
        return  # stop streaming

    system_prompt = """
Use ONLY the web context below.
Do NOT use prior knowledge.
If the web context is enough, answer directly.
If it is not enough, say you cannot confirm it from the web context.
"""  # force web-grounded answer

    user_prompt = f"WEB CONTEXT:\n{web_ctx}\n\nQUESTION:\n{query}"  # prompt text

    for chunk in llm.stream([("system", system_prompt), ("human", user_prompt)]):  # stream model output
        text = getattr(chunk, "content", "")  # get chunk text
        if text:  # if any text exists
            yield text  # yield it


def stream_pdf_answer(query, vs, use_web=False):  # stream answers using PDF context
    llm = get_llm()  # reuse cached local model

    docs = vs.similarity_search(query, k=3)  # retrieve relevant chunks
    context = "\n\n".join(d.page_content for d in docs)  # combine context

    web_ctx = web_context(query) if use_web else ""  # optional web context

    system_prompt = """
Answer using the local PDF context below.
If the answer is not present, say you do not know from the uploaded document.
"""  # PDF-only instruction

    user_prompt = f"""
LOCAL PDF CONTEXT:
{context if context else "No local context found."}

WEB CONTEXT:
{web_ctx if web_ctx else "No web context used."}

QUESTION:
{query}
"""  # full prompt

    for chunk in llm.stream([("system", system_prompt), ("human", user_prompt)]):  # stream model output
        text = getattr(chunk, "content", "")  # get chunk text
        if text:  # if any text exists
            yield text  # yield it