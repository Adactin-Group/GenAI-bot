import streamlit as st
from PyPDF2 import PdfReader
import docx
from langchain.text_splitter import RecursiveCharacterTextSplitter
import os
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
    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    documents = [Document(page_content=chunk) for chunk in text_chunks]  # Assign page_content
    vector_store = FAISS.from_documents(documents, embedding=embeddings)
    vector_store.save_local("faiss_index")
    return vector_store


def get_conversational_chain():
    prompt_template = """
    Answer the question as detailed as possible from the provided context, make sure to provide all the details. If the answer is not in the provided context, just say, 
    "the answer is not available in the context." Don't provide the wrong answer. give all the answers and the references\n\n
    Context:\n {context}?\n
    Question: \n{question}\n
    Answer:
    """
    model = ChatGoogleGenerativeAI(model="gemini-pro", temperature=0.7)

    prompt = PromptTemplate(template=prompt_template, input_variables=["context", "question"])
    chain = load_qa_chain(model, chain_type="stuff", prompt=prompt)
    return chain


def user_input(user_question, vector_store, chat_history):
    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    new_db = vector_store  # Use the existing vector store
    docs = new_db.similarity_search(user_question)
    chain = get_conversational_chain()
    response = chain.invoke(
        {"input_documents": docs, "question": user_question},
        return_only_outputs=True
    )
    chat_history.append(("You", user_question))
    chat_history.append(("Bot", response["output_text"]))
    return response["output_text"], chat_history


def main():
    st.set_page_config("Chat with Adactin Bot", page_icon="🤖")
    st.image("./images/adactin_logo.png", use_column_width=False, width=150)
    st.title("Chat with your Documents")
    files = st.file_uploader("Upload PDF, DOC/DOCX, Excel, or CSV Files", accept_multiple_files=True)

    # Initialize or retrieve vector store and chat history from session state
    if 'vector_store' not in st.session_state:
        st.session_state['vector_store'] = None
    if 'chat_history' not in st.session_state:
        st.session_state['chat_history'] = []

    vector_store = st.session_state['vector_store']
    chat_history = st.session_state['chat_history']

    if files and st.button("Submit & Process"):
        with st.spinner("Processing..."):
            raw_text = get_text_from_files(files)
            if not raw_text:  # Check for any errors during file reading
                st.error("Failed to read any files. Check for errors and try again.")
            else:
                text_chunks = get_text_chunks(raw_text)
                vector_store = get_vector_store(text_chunks)
                st.session_state['vector_store'] = vector_store
                st.success("Done")

    user_question = st.text_input("Ask a Question from the Files")
    if user_question:
        if vector_store is not None:
            response, chat_history = user_input(user_question, vector_store, chat_history)
            st.write("\nReply:")
            st.write(response)
        else:
            st.error("Please upload files and process them before asking questions.")

    # Save chat history in session state
    st.session_state['chat_history'] = chat_history

    st.subheader("The Chat History is")
    for role, text in chat_history:
        st.write(f"{role}: {text}")


if __name__ == "__main__":
    main()
