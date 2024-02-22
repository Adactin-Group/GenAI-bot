
import streamlit as st
from streamlit import session_state
from PyPDF2 import PdfReader
import os, docx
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
from htmltemplate import page_setup,set_png_as_page_bg, apply_footer, get_base64_of_bin_file, set_headerImage
from sql import init_connection, run_query, set_conn_login, connect_blob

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
