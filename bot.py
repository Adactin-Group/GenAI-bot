from dotenv import load_dotenv
import streamlit as st
import os
import google.generativeai as genai
import shutil
from PyPDF2 import PdfReader
import docx
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.docstore.document import Document
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.chains.question_answering import load_qa_chain
from langchain.prompts import PromptTemplate
import pandas as pd

load_dotenv()  ## loading all the environment variables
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


# def save_vector_store_local():
#     if os.path.exists("faiss_index"):
#         if not os.path.exists("release"):
#             os.makedirs("release")  # Create the 'release' directory if it doesn't exist
#         shutil.make_archive("faiss_index", 'zip', "faiss_index")
#         shutil.move("faiss_index.zip", "release/faiss_index.zip")
#     else:
#         print("faiss_index directory not found.")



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


def user_input(user_question, files, selected_output):
    if selected_output == "Gemini Response":
        response = get_gemini_response(user_question)
        st.subheader("The Response is")
        st.text(response)
        for chunk in response:
            st.text(chunk)
            st.session_state['chat_history'].append(("Bot", chunk))
    elif selected_output == "Document Analysis":
        with st.spinner(text="Analysing the files.."):
            raw_text = get_text_from_files(files)
            if not raw_text:  # Check for any errors during file reading
                st.error("Failed to read any files. Check for errors and try again.")
            else:
                text_chunks = get_text_chunks(raw_text)
                get_vector_store(text_chunks)
                # save_vector_store_local()  # Save vector store locally
                st.success("Document analysis done")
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


def main():
    st.set_page_config("Chat with Adactin Bot", page_icon="🤖")

    st.header("Chat with Adactin bot")

    input_question = st.text_input("Input: ", key="input")
    selected_output = st.radio("Select output:", ("Gemini Response", "Document Analysis"))

    files = st.file_uploader("Upload PDF, DOC/DOCX, Excel or CSV Files", accept_multiple_files=True)

    submit = st.button("Ask the question")

    if submit and input_question:
        if selected_output == "Gemini Response":
            response = get_gemini_response(input_question)
            st.subheader("The Response is")
            # Assuming there's a method or attribute to access text content
            for chunk in response:
                text_content = chunk.text  # Adjust this based on the actual structure of the response object
                st.write(text_content)  # Write the text content to the app
                st.session_state['chat_history'].append(("Bot", text_content))  # Append text content to chat history
        elif selected_output == "Document Analysis":
            user_input(input_question, files, selected_output)

    #st.subheader("The Chat History is")

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []
    #
    # if submit and input_question:
    #     st.session_state["chat_history"].append(("You", input_question))
    #     st.session_state["chat_history"].append(("Bot", get_gemini_response(input_question)))
    #
    # for role, text in st.session_state["chat_history"]:
    #     st.write(f"{role}: {text}")


if __name__ == "__main__":
    main()

