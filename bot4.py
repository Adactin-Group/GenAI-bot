import shutil

import streamlit as st
from streamlit import session_state
from PyPDF2 import PdfReader
import os, docx, base64
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import google.generativeai as genai
from langchain_community.vectorstores import FAISS
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.chains.question_answering import load_qa_chain
from langchain.prompts import PromptTemplate
from dotenv import load_dotenv
from langchain.docstore.document import Document
import pandas as pd

load_dotenv()
os.getenv("GOOGLE_API_KEY")
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))


def get_text_from_files(files):
    text = ""
    for file in files:
        if file.name.endswith(".pdf"):
            try:
                pdf_reader = PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text()
            except Exception as e:
                st.error(f"Error reading PDF file: {e}")
        elif file.name.endswith((".doc", ".docx")):
            try:
                doc = docx.Document(file)
                for paragraph in doc.paragraphs:
                    text += paragraph.text
            except Exception as e:
                st.error(f"Error reading DOC/DOCX file: {e}")
        elif file.name.endswith((".xlsx")):
            try:
                df = pd.read_excel(file)
                text += df.to_string()
            except Exception as e:
                st.error(f"Error reading Excel file: {e}")
        elif file.name.endswith((".csv")):
            try:
                df = pd.read_csv(file, encoding='latin1')
                text += df.to_string()
            except Exception as e:
                st.error(f"Error reading CSV file: {e}")
        else:
            st.error(f"Unsupported file type: {file.name}")
    return text


def get_text_chunks(text):
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=1000)
    chunks = text_splitter.split_text(text)
    return chunks


def get_vector_store(text_chunks):
    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001",
                                              google_api_key=os.environ.get("GOOGLE_API_KEY"))
    documents = [Document(page_content=chunk) for chunk in text_chunks]  # Assign page_content
    vector_store = FAISS.from_documents(documents, embedding=embeddings)
    vector_store.save_local("faiss_index")
    # return vector_store

def save_vector_store_local():
    if os.path.exists("faiss_index"):
        shutil.make_archive("faiss_index", 'zip', "faiss_index")
        shutil.move("faiss_index.zip", "release/faiss_index.zip")
    else:
        print("faiss_index directory not found.")

def get_conversational_chain():
    prompt_template = """
    Answer the following question based on the provided context. Prioritize using the information provided in the context before using your general understanding. Avoid adding information that is not mentioned in the context or contradicts it. If the answer cannot be found in the context, provide an answer based on your understanding and clearly indicate that it is not directly supported by the context. You can also include a confidence score (0-100) to indicate how certain you are about your answer.

    Context:\n {context}

    Question: \n {question}

    Answer: [answer] (Confidence score: [0-100])
    """
    model = ChatGoogleGenerativeAI(model="gemini-pro", temperature=0.7)

    prompt = PromptTemplate(template=prompt_template, input_variables=["context", "question"])
    chain = load_qa_chain(model, chain_type="stuff", prompt=prompt)
    return chain


def user_input(user_question):
    with st.spinner(text="Analysing the files.."):
        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001",
                                                  google_api_key=os.environ.get("GOOGLE_API_KEY"))
        new_db = FAISS.load_local("faiss_index", embeddings)
        docs = new_db.similarity_search(user_question)
        chain = get_conversational_chain()
        response = chain.invoke(
            {"input_documents": docs, "question": user_question},
            return_only_outputs=True
        )
        st.text("\nReply:")
        st.text_area(response["output_text"], disabled=True, key="response", height=300)


# @st.cache(allow_output_mutation=True)
def get_base64_of_bin_file(bin_file):
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()


def set_png_as_page_bg(png_file):
    bin_str = get_base64_of_bin_file(png_file)
    page_bg_img = f"""
    <style>
    [data-testid="stAppViewContainer"] > .main {{
    background-image: url("data:image/png;base64,%s");
    background-size: cover;
    background-position: center center;
    background-repeat: no-repeat;
    background-attachment: local;
    }}
    [data-testid="stHeader"] {{
    background: rgba(0,0,0,0);
    }}
    </style>  
    """ % bin_str

    st.markdown(page_bg_img, unsafe_allow_html=True)
    return


def set_headerImage(headerFile):
    bin_str = get_base64_of_bin_file(headerFile)
    page_bg_img = f"""
    <style>
    [data-testid="stHeader"] {{
    background-image: url("data:image/png;base64,%s");

    }}
    </style>  
    """ % bin_str

    st.markdown(page_bg_img, unsafe_allow_html=True)
    return


def page_setup():
    st.markdown(
        """
        <style>
        .reportview-container {
            width: 100%;
            padding-right: 0;
            padding-left: 0;
            }
        .main {
            max-width: 100%;
            background: linear-gradient(to bottom , #FFFFFF, #f0f2f6);
            }
        [data-testid="stAppViewBlockContainer"] {
            width: 100%; /* Set the width to 100% */
            max-width: 128rem; /* Set the max width to 128rem */
            margin: 0 auto; /* Center the container horizontally */
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            width: 80%; /* Set the width to 100% */
            max-width: 128rem; /* Set the max width to 128rem */
            margin: 0 auto; /* Center the container horizontally */
        }
        [data-testid="stExpander"] {
            width: 80%; /* Set the width to 100% */
            max-width: 128rem; /* Set the max width to 128rem */
            margin: 0 auto; /* Center the container horizontally */
        }
        [data-testid="stFileUploader"] {
            width: 100%; /* Set the width to 100% */
            margin-left: 0%; /* Set the max width to 128rem */
        }

    [data-testid="textInputRootElement"] {
            width: 100%; /* Set the width to 100% */
            margin-left: 0%; /* Set the max width to 128rem */
        }

        [data-testid="baseButton-secondary"] {
            margin-left: 30%; /* Set the max width to 128rem */
        } 
     [data-testid="stHeader"] {

                    background-repeat: no-repeat;
                    background-position: 1%;
                    height: 11%;
                    background-size: 5%;
        }
        [data-testid="stButton"] {
            display: inline-block;
            width:15%;
             margin-left: 15%;
        }
     [data-testid="stIFrame"]{
            color-scheme : unset !important;
            height:5rem;
        }

        </style>
        """,
        unsafe_allow_html=True
    )

    custom_html = """
    <div class="banner">
        <h1 class="chat-title pulse-text">How may I assist you today</h1>
    </div>

    <div>
        <h5 class="chat-subtitle">(Please login or register to get started...)</h5>

    <style>
        .banner {
            display: flex;
            align-items: center;
            justify-content: center;
            width: 100%;
            padding-left: 0%;
            color-scheme : unset;

        }

        .banner img {
            width: 100px; /* Adjust the width of the image as needed */
            margin-right: auto; /* Add some space between the image and the text */

        }

        .chat-title {
            text-align: center;
            font-family: Arial, sans-serif;
            margin-right: 38%;

        }

        .chat-subtitle {
            text-align: center;
            font-family: Arial, sans-serif;
            margin-right: 15%;
            height: 5px;
            font-style: italic
        }


    </style>
    """
    # Display the custom HTML
    st.components.v1.html(custom_html)
    return


def apply_footer():
    footer = """
        <div class="footer">
        <p>Copyright © 2024 Adactin Group Pty Ltd . All rights reserved. Privacy Policy</p>
        </div>

        <style>
        a:link , a:visited{
        color: blue;
        background-color: transparent;
        text-decoration: underline;
        }

        a:hover,  a:active {
        color: red;
        background-color: transparent;
        text-decoration: underline;
        }

        .footer {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: white;
        color: black;
        text-align: center;
        }
        </style>

        """
    st.markdown(footer, unsafe_allow_html=True)
    return


def set_conn_login():
    # default login session
    if "login" not in session_state:
        session_state.login = False
        session_state.username = ''

    # MySQL connection  - TBC = to be commented if mysql not installed
    # conn = pymysql.connect(host='localhost', user='root', password='sa123', db='botlogins')

    st.sidebar.markdown("""
            <style>
                div[data-testid="column"] {
                    width: fit-content !important;
                    flex: unset;
                }
                div[data-testid="column"] * {
                    width: fit-content !important;
                }
            </style>
            """, unsafe_allow_html=True)

    st.sidebar.markdown("## Login")
    with st.sidebar:
        username = st.text_input('Username')
        password = st.text_input('Password', type="password")

    col1, col2, col3 = st.sidebar.columns([1, 1, 1])

    with col1:
        loginbutton = st.sidebar.button('Login')

    with col2:
        registerbutton = st.sidebar.button('Register')

    with col3:
        cancelbutton = st.sidebar.button('Cancel')

    if loginbutton:
        # Check logged in user with Database - TBC = next 5 lines to be commented if mysql not installed
        # cursor = conn.cursor()
        # query = 'SELECT * FROM users WHERE username=%s AND password=%s'
        # values = (username, password)
        # cursor.execute(query, values)
        # record = cursor.fetchone()
        # Uncomment this is if mysql not installed
        record = True
        if record:
            session_state.login = True
            session_state.username = username
            st.session_state.sidebar_state = 'collapsed'
            st.experimental_rerun()
        else:
            st.warning('Incorrect username or password')

    if registerbutton:
        session_state.username = 0
        st.session_state.sidebar_state = 'collapsed'
        st.experimental_rerun()

    if cancelbutton:
        session_state.username = ''
        session_state.login = False

    # Close DB connection - TBC = next 5 lines to be commented if mysql not installed
    # conn.close()

    return


def main():
    # st.set_page_config("Adactin Bot", page_icon=":🤖:",initial_sidebar_state='expanded')
    # set_png_as_page_bg('./images/AIImagesBG.png')
    if 'sidebar_state' not in st.session_state:
        st.session_state.sidebar_state = 'expanded'

    st.set_page_config("Adactin Bot", page_icon=":🤖:", initial_sidebar_state=st.session_state.sidebar_state)

    page_setup()
    set_headerImage('adactin_logo.png')
    is_FileReadingEnabled = False
    set_conn_login()

    # Check login state
    if session_state.login == True:
        # st.sidebar.write('Hello {}!'.format(session_state.username))
        # st.sidebar.sidebar_state = 'collapsed'
        with st.container(border=True):
            files = st.file_uploader("Upload PDF, DOC/DOCX, Excel or CSV Files", accept_multiple_files=True)
            if is_FileReadingEnabled:
                with st.spinner("Processing..."):
                    raw_text = get_text_from_files(files)
                    if not raw_text:  # Check for any errors during file reading
                        st.error("Failed to read any files. Check for errors and try again.")
                    else:
                        text_chunks = get_text_chunks(raw_text)
                        get_vector_store(text_chunks)
                        save_vector_store_local()  # Save vector store locally
                        st.success("Done")

        with st.container(border=True):
            user_question = st.text_input("",
                                          value="",
                                          key="user_input",
                                          placeholder="Chat with Adactin Bot",
                                          )
            if user_question:
                if files:
                    is_FileReadingEnabled = True
                    user_input(user_question)
                    is_FileReadingEnabled = False
    else:
        st.write('')
        # Login UI

    if session_state.username == 0:
        registerContainer = st.container(border=True)
        with registerContainer:
            username = st.text_input('Enter Username')
            password = st.text_input('Enter Password', type="password")
            confirmpassword = st.text_input('Confirm Password', type="password")
            email = st.text_input('Enter Email')
            registeruser = st.button("Register User")
            if registeruser:
                st.success("User registered successfully. Please login and get started...")
                st.session_state.sidebar_state = 'expanded'
                st.session_state.username = 1
                st.rerun()
                # registerContainer.empty()
                # st.experimental_rerun()

    # region Footer
    apply_footer()
    # end region


if __name__ == "__main__":
    main()


# merged with all the UI and working files
