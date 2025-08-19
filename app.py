import streamlit as st
import json
import os
import io
import sys

# Import your claims processing logic
from src.claimproc.main import run_claims_pipeline

st.set_page_config(layout="wide")
st.title("🏥 Multi-Agent Healthcare Claims Triage System (STATIC DEMO MODE)")

st.sidebar.header("Demo Options")
st.sidebar.write("This demo runs a static, hardcoded pipeline to show output format.")
if st.sidebar.button("Run Static Demo Pipeline"):
    st.session_state['run_pipeline'] = True

# Main area display
st.header("Pipeline Output")

if 'run_pipeline' in st.session_state and st.session_state['run_pipeline']:
    st.info("Running static demo pipeline... Displaying pre-defined output.")
    
    # Capture stdout/stderr to display in Streamlit
    old_stdout = sys.stdout
    redirected_output = io.StringIO()
    sys.stdout = redirected_output

    try:
        # Call with dummy input, as actual processing is bypassed in main.py for static demo
        final_report_markdown = run_claims_pipeline("[]")
        
        output_str = redirected_output.getvalue()
        sys.stdout = old_stdout # Restore stdout

        st.subheader("Console Output Log:")
        st.code(output_str, language='bash') # Display the raw console log

        st.subheader("🚀 Final Audit Summary Report (STATIC):")
        st.markdown(final_report_markdown)

        # Display individual claim routing from file
        if os.path.exists('routing_output.json'):
            with open('routing_output.json', 'r', encoding='utf-8') as f:
                routed_claims = json.load(f)
            st.subheader("Individual Claim Routing Decisions (STATIC):")
            st.dataframe(routed_claims)
        
        st.success("Static demo complete!")

    except Exception as e:
        output_str = redirected_output.getvalue()
        sys.stdout = old_stdout # Restore stdout
        st.error(f"An error occurred during static demo: {e}")
        st.code(output_str, language='bash')
    
    st.session_state['run_pipeline'] = False # Reset for next run

st.markdown("---")
st.info("No actual LLM calls or dynamic processing occurs in this demo mode.")