import streamlit as st

from gestao_odontologica.ui import render_app


st.set_page_config(
    page_title="Gestão Odontológica",
    page_icon="🦷",
    layout="wide",
)

render_app()
