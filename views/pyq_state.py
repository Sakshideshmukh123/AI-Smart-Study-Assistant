"""Keeps the question analysis in step with the uploaded papers."""

import streamlit as st
from services.pyq_engine import run_pyq_analysis


def current_pyq_results() -> list[dict]:
    """Return the analysis, running it again only when the papers have changed."""
    papers = st.session_state.documents["PYQ Papers"]
    signature = sorted((name, hash(doc["text"])) for name, doc in papers.items())
    if st.session_state.get("pyq_signature") != signature:
        st.session_state.pyq_results = run_pyq_analysis(papers) if papers else []
        st.session_state.pyq_signature = signature
    return st.session_state.pyq_results
