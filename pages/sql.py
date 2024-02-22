import streamlit as st
import pyodbc
import time
import os
from streamlit import session_state
from azure.storage.blob import ContainerClient
from azure.storage.blob import BlobServiceClient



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

    concatenated_text = ""
  
    blob_service_client = BlobServiceClient.from_connection_string(connection_string)
    container_client = blob_service_client.get_container_client(container)

    blob_list = container_client.list_blobs()

    for blob in blob_list:

        blob_client = container_client.get_blob_client(blob)
        st.write(blob.name + ' - ' + blob.last_modified.strftime('%m/%d/%Y, %H:%M:%S') + '\n')

        download_stream = blob_client.download_blob()
        blob_text = download_stream.readall().decode("latin-1")

        # Append the blob text to the concatenated text
        concatenated_text += blob_text
        # print("concatenate ..........",concatenated_text)

    return concatenated_text
