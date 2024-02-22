import streamlit as st
import base64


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
