import streamlit as st
import base64
from streamlit import session_state
import pyodbc
import time
import os
from dotenv import load_dotenv
load_dotenv()

def get_base64_of_bin_file(bin_file):
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()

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

def init_connection():
    time.sleep(1)
    return pyodbc.connect(os.getenv("SQL_CON"))

def run_query(query,conn):
    try:
        with conn.cursor() as cur:
            cur.execute(query)
            records = cur.fetchall()
            print('got records')
            print(records)
            return records
    except pyodbc.Error as pe:
        print("Error:", pe)
                
def set_conn_login(username, password):
    # default login session
    if "authState" not in session_state:
        session_state.authState = False
        st.session_state.username = ''
        
    record = run_query("SELECT * from botusers where username='" + username + "' AND password='"+ password +"';",init_connection())
    if record:
        session_state.authState = True
        st.session_state.username = username
        st.session_state.sidebar_state = 'collapsed'
        return True
    else:
        session_state.authState = False
        st.session_state.username = ''
        st.warning('Incorrect username or password')
        return False
            

    # if clearbutton:
    #     username = ""
    #     password = ""
    #     st.session_state.username = ''
    #     session_state.authState = False
    return