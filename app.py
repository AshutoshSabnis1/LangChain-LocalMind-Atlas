import os  # used for folders and file paths
import re  # used to detect name phrases
import time  # used to measure answer generation time
import streamlit as st  # used to build the web app

import config  # imports app settings
import auth  # imports OTP functions
import rag  # imports RAG functions
import base64 # used to encode profile image for display

st.set_page_config(  # configure browser tab and layout
    page_title="LocalMind Atlas",  # title
    page_icon="🗺️",  # icon
    layout="wide",  # wide screen
)  # end page config

rag.init_db()  # create SQLite table if missing

if "logged_in" not in st.session_state:  # login flag
    st.session_state.logged_in = False  # default false

if "user_email" not in st.session_state:  # user email
    st.session_state.user_email = ""  # default empty

if "expected_otp" not in st.session_state:  # OTP value
    st.session_state.expected_otp = ""  # default empty

if "otp_email" not in st.session_state:  # OTP email
    st.session_state.otp_email = ""  # default empty

if "user_name" not in st.session_state:  # remembered name in this session
    st.session_state.user_name = ""  # default empty

if "vectorstore" not in st.session_state:  # PDF knowledge base
    st.session_state.vectorstore = None  # no index yet

if "messages_general" not in st.session_state:  # general chat history
    st.session_state.messages_general = []  # empty list

if "messages_pdf" not in st.session_state:  # PDF chat history
    st.session_state.messages_pdf = []  # empty list

if "processing" not in st.session_state:  # blocks another prompt while answering
    st.session_state.processing = False  # default idle

if "kb_cleared" not in st.session_state:  # tracks whether KB was cleared
    st.session_state.kb_cleared = False  # default false

st.markdown(  # custom styles
    """
    <style>
        .main {
            background: #0e1117;
        }
        .title-box {
            padding: 1rem 1.2rem;
            border-radius: 18px;
            background: linear-gradient(135deg, #1f2937, #111827);
            border: 1px solid #2b3440;
            margin-bottom: 1rem;
        }
        .small-muted {
            color: #9ca3af;
            font-size: 0.95rem;
        }
    </style>
    """,
    unsafe_allow_html=True,  # allow HTML
)  # end styles

st.markdown(  # header
    """
    <div class="title-box">
        <h1>🗺️ LocalMind Atlas</h1>
        <p class="small-muted">Offline PDF chat with FAISS, SQLite metadata, and optional web augmentation.</p>
    </div>
    """,
    unsafe_allow_html=True,  # render HTML
)  # end header

with st.sidebar:  # sidebar area
    st.header("🔐 Login")  # login heading

    if not st.session_state.logged_in:  # show login UI
        email = st.text_input("Email", value=st.session_state.otp_email)  # ask for email

        if st.button("Send OTP"):  # send OTP button
            if not email.strip():  # empty input check
                st.error("Enter your email first.")  # show error
            else:  # valid email
                otp = auth.generate_otp()  # generate OTP
                try:  # send email safely
                    auth.send_otp_email(email.strip(), otp)  # send OTP email
                    st.session_state.expected_otp = otp  # store OTP in session
                    st.session_state.otp_email = email.strip()  # store email in session
                    st.success("OTP sent to your email.")  # success message
                except Exception as e:  # SMTP failure
                    st.error(f"SMTP error: {e}")  # show error

        if st.session_state.expected_otp:  # show OTP input after sending
            entered = st.text_input("Enter OTP", type="password")  # OTP input
            if st.button("Verify OTP"):  # verify button
                if entered == st.session_state.expected_otp:  # compare OTP
                    st.session_state.logged_in = True  # mark logged in
                    st.session_state.user_email = st.session_state.otp_email  # save email
                    st.session_state.vectorstore = None if st.session_state.kb_cleared else rag.load_index(st.session_state.user_email)  # reload index if any
                    st.success("Login successful.")  # success
                    st.rerun()  # refresh app
                else:  # wrong OTP
                    st.error("Wrong OTP.")  # show error

    else:  # already logged in
        st.success(f"Logged in as {st.session_state.user_email}")  # show email

        chat_mode = st.radio(  # choose chat mode
            "Chat mode",  # label
            ["General Chat", "PDF Chat"],  # available modes
            index=0,  # default mode
        )  # end radio

        if st.button("Logout"):  # logout button
            for key in ["logged_in", "user_email", "expected_otp", "otp_email", "user_name", "vectorstore", "messages_general", "messages_pdf", "processing", "kb_cleared"]:  # clear state
                st.session_state.pop(key, None)  # remove key safely
            st.rerun()  # refresh app

if not st.session_state.logged_in:  # block app until login
    st.info("Login with email OTP to continue.")  # instruction


    # === Profile Card UI ===
    st.markdown("""
    <style>
    .profile-card {
        display: flex;
        align-items: center;
        gap: 15px;
        padding: 18px;
        border-radius: 18px;
        background: linear-gradient(135deg, #1f2937, #111827);
        border: 1px solid #2b3440;
        margin-top: 20px;
        box-shadow: 0px 4px 20px rgba(0,0,0,0.4);
    }
    .profile-img {
        width: 70px;
        height: 70px;
        border-radius: 50%;
        object-fit: cover;
        border: 2px solid #4f46e5;
    }
    .profile-text {
        color: white;
    }
    .profile-name {
        font-size: 18px;
        font-weight: bold;
        color: #60a5fa;
    }
    .profile-details {
        font-size: 14px;
        color: #9ca3af;
    }
    </style>
    """, unsafe_allow_html=True)

    with open("photo.jpg", "rb") as img_file:
        img_base64 = base64.b64encode(img_file.read()).decode()

    st.markdown(f"""
    <div class="profile-card">
        <img src="data:image/jpg;base64,{img_base64}" class="profile-img">
        <div class="profile-text">
            <div class="profile-name">👨‍💻 Ashutosh Sabnis</div>
            <div class="profile-details">📧 ashutoshsabnis.24@gmail.com</div>
            <div class="profile-details">📱 +91 8446064522</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()  # stop rendering below


user_upload_dir = rag.get_user_upload_dir(st.session_state.user_email)  # per-user upload folder
os.makedirs(user_upload_dir, exist_ok=True)  # create folder if missing

if chat_mode == "General Chat":  # show general chat section
    st.subheader("🌐 General Chat")  # section title

    web_search = st.toggle("Enable web search", value=False)  # web search toggle only here

    for msg in st.session_state.messages_general:  # show past messages
        with st.chat_message(msg["role"]):  # create bubble
            st.markdown(msg["content"])  # render text

elif chat_mode == "PDF Chat":  # show PDF chat section
    st.subheader("📁 Upload PDF")  # upload title
    st.caption("Only one PDF at a time. Maximum size: 10 MB for faster processing.")  # file size note

    uploaded_file = st.file_uploader(  # upload widget
        "Choose a PDF file",  # label
        type=["pdf"],  # only PDFs
        accept_multiple_files=False,  # only one file at a time
    )  # end uploader

    col1, col2 = st.columns([1, 1])  # two columns
    with col1:  # left
        build_clicked = st.button("Build / Rebuild Knowledge Base")  # build button
    with col2:  # right
        clear_clicked = st.button("Clear Knowledge Base")  # clear button

    if uploaded_file:  # if file selected
        file_size_mb = uploaded_file.size / (1024 * 1024)  # convert bytes to MB
        st.success(f"Selected file: {uploaded_file.name} ({file_size_mb:.2f} MB)")  # show file info

    if build_clicked:  # if build clicked
        if not uploaded_file:  # no file uploaded
            st.warning("Upload one PDF file first.")  # warn user
        else:  # file exists
            file_size_mb = uploaded_file.size / (1024 * 1024)  # convert bytes to MB

            if file_size_mb > 10:  # size limit check
                st.error("PDF must be 10 MB or smaller.")  # stop large file
            else:  # valid file size
                saved_paths = []  # valid PDFs
                blocked = []  # image-only PDFs

                with st.spinner("Uploading and processing PDF..."):  # loading indicator
                    path = os.path.join(user_upload_dir, uploaded_file.name)  # save path
                    with open(path, "wb") as f:  # open file for writing
                        f.write(uploaded_file.getbuffer())  # save bytes

                    if rag.is_image_only_pdf(path):  # check if PDF has text
                        blocked.append(uploaded_file.name)  # block image-only PDF
                    else:  # valid text PDF
                        saved_paths.append(path)  # keep file

                if blocked:  # if blocked
                    st.error(f"Blocked image-only PDF: {blocked[0]}")  # show error

                if saved_paths:  # if valid file
                    rag.save_metadata(st.session_state.user_email, saved_paths)  # save metadata
                    st.session_state.vectorstore = rag.build_vectorstore(saved_paths)  # build FAISS
                    rag.save_index(st.session_state.vectorstore, st.session_state.user_email)  # save index
                    st.session_state.messages_pdf = []  # clear PDF chat history
                    st.session_state.kb_cleared = False  # allow index use again
                    st.success("Uploaded successfully. Knowledge base is ready.")  # success message

    if clear_clicked:  # if clear clicked
        rag.delete_user_data(st.session_state.user_email)  # delete PDFs, index, metadata
        st.session_state.vectorstore = None  # remove index from memory
        st.session_state.messages_pdf = []  # clear PDF chat history
        st.session_state.kb_cleared = True  # prevent old index reload
        st.success("Knowledge base cleared.")  # confirmation
        st.rerun()  # refresh app

    st.divider()  # separator
    st.subheader("💬 PDF Chat")  # chat title

    for msg in st.session_state.messages_pdf:  # show PDF history
        with st.chat_message(msg["role"]):  # bubble
            st.markdown(msg["content"])  # render text

placeholder = "Ask anything" if chat_mode == "General Chat" else "Ask something about your documents"  # input text

query = st.chat_input(  # single GPT-style footer input
    placeholder,  # placeholder text
    disabled=st.session_state.processing,  # block while answering
)  # end chat input

if query and not st.session_state.processing:  # when user submits a question
    st.session_state.processing = True  # lock input until answer finishes
    start_time = time.perf_counter()  # start timer

    try:  # guard the whole response flow
        if chat_mode == "General Chat":  # general chat flow
            st.session_state.messages_general.append({"role": "user", "content": query})  # save user message

            with st.chat_message("user"):  # user bubble
                st.markdown(query)  # render user text

            name_match = re.search(r"\bmy name is\s+(.+)$", query, re.I)  # detect self-introduction
            asks_name = re.search(r"\bwhat is my name\b", query, re.I)  # detect name question

            if name_match:  # if user tells their name
                st.session_state.user_name = name_match.group(1).strip(" .!?,")  # remember name
                answer = f"Nice to meet you, {st.session_state.user_name}!"  # greet user
            elif asks_name:  # if user asks their name
                if st.session_state.user_name:  # if name is known
                    answer = f"Your name is {st.session_state.user_name}."  # return name
                else:  # if name not known yet
                    answer = "I do not know your name yet. Tell me by saying: my name is ..."  # ask user
            else:  # normal general question
                if web_search:  # web search enabled
                    st.info("🌐 Web search enabled — using live search results.")  # notify user
                    with st.spinner("Searching web and thinking..."):  # loading indicator
                        answer = st.write_stream(rag.stream_web_answer(query))  # stream live web answer
                else:  # web search disabled
                    with st.spinner("Thinking..."):  # loading indicator
                        answer = st.write_stream(rag.stream_general_answer(query, st.session_state.user_name))  # stream Ollama answer

            elapsed = time.perf_counter() - start_time  # compute elapsed time
            answer = f"{answer}\n\n⏱️ Answer generated in {elapsed:.2f} seconds."  # add timing note

            with st.chat_message("assistant"):  # assistant bubble
                st.markdown(answer)  # show final answer with time

            st.session_state.messages_general.append({"role": "assistant", "content": answer})  # save reply

        else:  # PDF chat flow
            st.session_state.messages_pdf.append({"role": "user", "content": query})  # save user message

            with st.chat_message("user"):  # user bubble
                st.markdown(query)  # render user text

            if st.session_state.vectorstore:  # if KB exists
                with st.spinner("Thinking..."):  # loading indicator
                    answer = st.write_stream(rag.stream_pdf_answer(query, st.session_state.vectorstore, use_web=False))  # stream PDF answer
            else:  # if no KB
                with st.spinner("Thinking..."):  # loading indicator
                    answer = st.write_stream(rag.stream_general_answer(query, st.session_state.user_name))  # fallback to general chat

            elapsed = time.perf_counter() - start_time  # compute elapsed time
            answer = f"{answer}\n\n⏱️ Answer generated in {elapsed:.2f} seconds."  # add timing note

            
            st.session_state.messages_pdf.append({"role": "assistant", "content": answer})  # save reply

    finally:  # always unlock input
        st.session_state.processing = False  # allow next question