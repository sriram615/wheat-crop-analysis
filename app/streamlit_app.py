"""Wheat leaf disease screening: research prototype (Streamlit).

Run from this folder:  streamlit run streamlit_app.py
Pages live in app_pages/. Uploaded images are processed in memory and are not saved.
"""
import streamlit as st

st.set_page_config(page_title="Wheat leaf screening (research prototype)", layout="wide")

nav = st.navigation([
    st.Page("app_pages/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("app_pages/single_photo.py", title="Score one photo", icon=":material/eco:"),
    st.Page("app_pages/batch.py", title="Score many photos", icon=":material/grid_view:"),
])
nav.run()
