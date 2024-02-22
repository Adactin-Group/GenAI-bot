
import streamlit as st
from streamlit import session_state
from PyPDF2 import PdfReader
import os, docx, base64, time, pyodbc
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
from azure.storage.blob import ContainerClient
from azure.storage.blob import BlobServiceClient


load_dotenv()
os.getenv("GOOGLE_API_KEY")
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# function to load Gemini Pro model and get responses
model = genai.GenerativeModel("gemini-pro")
chat = model.start_chat(history=[])


def get_gemini_response(question):
    response = chat.send_message(question, stream=True)
    return response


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
        }
     [data-testid="stIFrame"]{
            color-scheme : unset !important;
            height:5rem;
        }

        </style>
        """,
        unsafe_allow_html=True
    )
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


@st.cache_resource
def init_connection():
    time.sleep(1)
    return pyodbc.connect(os.getenv("SQL_CON"))
    # + st.secrets["server"]


def run_query(query, conn):
    try:
        with conn.cursor() as cur:
            cur.execute(query)
            return cur.fetchall()
    except pyodbc.Error as pe:
        print("Error:", pe)
    # finally:
    # conn.close()


def set_conn_login():
    # default login session
    if "authState" not in session_state:
        session_state.authState = False
        st.session_state.username = ''

    st.sidebar.markdown("## Login")
    with st.sidebar:
        username = st.text_input('Username')
        password = st.text_input('Password', type="password")

    col1, col2 = st.sidebar.columns(2)
    with col1:
        loginbutton = st.sidebar.button('Login')

    with col2:
        clearbutton = st.sidebar.button('Clear')

    if loginbutton:
        # conn = open_conn()
        # record = run_query("SELECT * from botusers where username='" + username + "' AND password='" + password + "';",
        #                   init_connection())
        record = True
        if record:
            session_state.authState = True
            st.session_state.username = username
            st.session_state.sidebar_state = 'collapsed'
            # close_conn(conn)
            st.rerun()
        else:
            session_state.authState = False
            st.session_state.username = ''
            # close_conn(conn)
            st.warning('Incorrect username or password')

    if clearbutton:
        username = ""
        password = ""
        st.session_state.username = ''
        session_state.authState = False
    return


# def connect_blob():
#     # Set the connection string, container name, and blob name
#     connection_string = os.getenv("BLOB_CON")
#     container = os.getenv("BLOB_CONTAINER")
#     account_url = os.getenv("BLOB_ACC_URL")
#     account_name = os.getenv("BLOB_ACC_NAME")
#     account_key = os.getenv("BLOB_ACC_KEY")
#     conatinerblob = ContainerClient.from_connection_string(conn_str=connection_string, container_name=container)
#     blob_list = conatinerblob.list_blobs()
#     st.write("List of uploaded files :")
#     for blob in blob_list:
#         st.write(blob.name + '\n')
#         # blob_client = conatinerBlob.get_blob_client(blob)
#         # st.write(blob_client.download_blob(offset=1, length=100).read())
#         # st.write(blob_client.download_blob().readall())
#         # st.write(blob_client.download_blob(offset=1,length=100).chunks)

def connect_blob():
    # Set the connection string, container name, and blob name
    connection_string = os.getenv("BLOB_CON")
    container = os.getenv("BLOB_CONTAINER")

    # Initialize an empty string to store the concatenated text
    concatenated_text = ""

    # Create a BlobServiceClient using the connection string
    blob_service_client = BlobServiceClient.from_connection_string(connection_string)

    # Get a reference to the container
    container_client = blob_service_client.get_container_client(container)

    # List blobs in the container
    blob_list = container_client.list_blobs()

    # Iterate over blobs and download their content
    for blob in blob_list:
        # Get a blob client for the current blob
        blob_client = container_client.get_blob_client(blob)
        st.write(blob.name + ' - ' + blob.last_modified.strftime('%m/%d/%Y, %H:%M:%S') + '\n')

        # Download blob content as a stream
        download_stream = blob_client.download_blob()

        # Read the content of the stream as text
        blob_text = download_stream.readall().decode("latin-1")

        # Append the blob text to the concatenated text
        concatenated_text += blob_text
        # print("concatenate ..........",concatenated_text)

    return concatenated_text

def user_input(user_question):
    if not user_question:
        st.error("Enter your question here.")
        return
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
        st.text_area(response["output_text"], disabled=True, key="response")


def main():
    if 'sidebar_state' not in st.session_state:
        st.session_state.sidebar_state = 'expanded'
    if 'username' not in st.session_state:
        st.session_state.username = ''

    st.set_page_config("Adactin Bot", page_icon=":🤖:", initial_sidebar_state=st.session_state.sidebar_state)
    st.header(st.session_state.username + ', How may I assist you in finding what you are looking for today ',
              divider='rainbow')
    page_setup()
    set_headerImage('./images/adactin_logo.png')
    is_FileReadingEnabled = False
    set_conn_login()

    # submit = st.button("Ask the question")

    # Check login state
    if session_state.authState == True:
        searchoptions = st.radio("Search ", ["In Memory", "Storage", "Gemini Response"], index=0, horizontal=True,
                                 label_visibility='visible')
        if searchoptions == 'In Memory':
            with st.container(border=True):
                files = st.file_uploader("Upload PDF, DOC/DOCX, Excel or CSV Files", accept_multiple_files=True)
                user_question = st.text_input("",
                                              value="",
                                              key="user_input",
                                              placeholder="Ask your question")
                if files:
                    is_FileReadingEnabled = True
                    raw_text = get_text_from_files(files)
                    if not raw_text:  # Check for any errors during file reading
                        st.error("Failed to read any files. Check for errors and try again.")
                    else:
                        text_chunks = get_text_chunks(raw_text)
                        get_vector_store(text_chunks)
                        user_input(user_question)
        elif searchoptions == 'Storage':
            user_question = st.text_input("",
                                          value="",
                                          key="user_input",
                                          placeholder="Ask your question")

            raw_text = connect_blob()
            # print("raw text values",raw_text)
            text_chunks = get_text_chunks(raw_text)
            get_vector_store(text_chunks)
            user_input(user_question)
        elif searchoptions == 'Gemini Response':
            user_question = st.text_input("",
                                          value="",
                                          key="user_input",
                                          placeholder="Ask your question")
            if user_question:
                response = get_gemini_response(user_question)
                for chunk in response:
                    text_content = chunk.text
                    st.write(text_content)  # Assuming you want to print text_chunks here
                    st.session_state['chat_history'].append(("Bot", text_content))

            if user_question:
                # if files:
                is_FileReadingEnabled = True
                user_input(user_question)
                is_FileReadingEnabled = False

            if "chat_history" not in st.session_state:
                st.session_state["chat_history"] = []


    else:
        st.write('')

        # Login UI

    # region Footer
    apply_footer()
    # end region


if __name__ == "__main__":
    main()
