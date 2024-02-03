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
import logging
logging.basicConfig(level=logging.INFO)

load_dotenv()
google_api_key=os.getenv("GOOGLE_API_KEY")
genai.configure(google_api_key=os.getenv("GOOGLE_API_KEY"))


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
        else:
            st.error(f"Unsupported file type: {file.name}")
    return text


def get_text_chunks(text):
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=1000)
    chunks = text_splitter.split_text(text)
    return chunks


def get_vector_store(text_chunks):
    logging.info("GOOGLE_API_KEY: %s", os.environ.get('GOOGLE_API_KEY'))
    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", google_api_key=os.environ.get('GOOGLE_API_KEY'))
    documents = [Document(page_content=chunk) for chunk in text_chunks]  # Assign page_content
    vector_store = FAISS.from_documents(documents, embedding=embeddings)
    # vector_store.save_local("faiss_index")
    return vector_store


def get_conversational_chain():
    prompt_template = """
    Answer the question as detailed as possible from the provided context, make sure to provide all the details,
    with reference to the documents it's taken from. If the answer is not in the provided context, just say, 
    "the answer is not available in the context." Don't provide the wrong answer. If the answer is contradicting, 
    give all the answers and the references\n\n
    Context:\n {context}?\n
    Question: \n{question}\n

    Answer:
    """

    model = ChatGoogleGenerativeAI(model="gemini-pro", temperature=0.7)
    prompt = PromptTemplate(template=prompt_template, input_variables=["context", "question"])
    chain = load_qa_chain(model, chain_type="stuff", prompt=prompt)

    return chain


def user_input(user_question):
    # if doc_references is None:
    #     st.warning("Please upload files and click 'Process' before asking a question.")
    #     return

    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", google_api_key=os.environ.get('GOOGLE_API_KEY'))
    new_db = FAISS.load_local("faiss_index", embeddings)
    docs = new_db.similarity_search(user_question)

    chain = get_conversational_chain()
    response = chain.invoke(
        {"input_documents": docs, "question": user_question},
        return_only_outputs=True
    )

    # st.write("Reference:")
    # for ref, content in doc_references.items():
    #     st.write(f"- {ref}: {content}")

    st.write("\nReply:")
    st.write(response["output_text"])


def main():
    st.set_page_config("Chat PDF", page_icon=":books:")
    st.image("./adactin_logo.jpg", use_column_width=False, width=150)
    st.title("Chat with your Documents")
    files = st.file_uploader("Upload PDF or DOC/DOCX Files", accept_multiple_files=True)
    if st.button("Submit & Process"):
        with st.spinner("Processing..."):
            raw_text = get_text_from_files(files)
            if not raw_text:  # Check for any errors during file reading
                st.error("Failed to read any files. Check for errors and try again.")
            else:
                text_chunks = get_text_chunks(raw_text)
                get_vector_store(text_chunks)
                st.success("Done")

    user_question = st.text_input("Ask a Question from the Files")

    if user_question:
        user_input(user_question)


if __name__ == "__main__":
    main()


