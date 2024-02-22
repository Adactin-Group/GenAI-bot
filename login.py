import streamlit as st
import common.commonutil as common

def authenticate(username, password):
    # hardcoded username and password
    if username == "test" and password == "test":
        return True
    else:
        return False
    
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
            background: powderblue;
            }
        [data-testid="stAppViewBlockContainer"] {
            width: 100%; /* Set the width to 100% */
            max-width: 128rem; /* Set the max width to 128rem */
            margin: 0 auto; /* Center the container horizontally */
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            width: 25%; /* Set the width to 100% */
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
                    background-color: powderblue
        }
        [data-testid="stButton"] {
            display: inline-block;
            margin-left: 10%;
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

# Define the login page
def login():
    username = st.text_input("Username", key="username_input")
    password = st.text_input("Password", type="password", key="password_input")
    if st.button("Login",key="login"):
        if common.set_conn_login(username, password):
            st.success("Login Successful!")
            return True
        else:
            st.error("Invalid Username or Password")
            return False

def redirected_page():
    st.switch_page("pages/bot4.py") 

def main():
    st.set_page_config("Adactin Login", page_icon=":🤖:", initial_sidebar_state="collapsed")
    common.set_headerImage('./images/adactin_logo.png')
    page_setup()
    common.apply_footer()
    if not login():
        return
    else:
        redirected_page()


if __name__ == "__main__":
    main()
