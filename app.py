import streamlit as st
import json
import os
import io
import sys

# Import your claims processing logic
from src.claimproc.main import run_claims_pipeline # Assuming src.claimproc.main is callable as a module

st.set_page_config(layout="wide")
st.title("🏥 Multi-Agent Healthcare Claims Triage System")

st.sidebar.header("Claim Input")
input_method = st.sidebar.radio("Choose input method:", ("Generate Claims (Gemini)", "Upload JSON File", "Paste JSON Text"))

claims_data_input = ""
claims_prompt = ""

if input_method == "Generate Claims (Gemini)":
    claims_prompt = st.sidebar.text_area(
        "Prompt for Gemini to generate claims:",
        "Generate 8 diverse healthcare claims for August 2025, including some outpatient, some inpatient, one with an invalid CPT code 'XYZ123', one for member MBR003, and one high-cost claim for procedure 99285.",
        height=100
    )
    if st.sidebar.button("Generate & Process Claims"):
        st.session_state['run_pipeline'] = True
        st.session_state['claims_prompt'] = claims_prompt
        st.session_state['input_type'] = 'prompt'

elif input_method == "Upload JSON File":
    uploaded_file = st.sidebar.file_uploader("Upload claims JSON file", type="json")
    if uploaded_file is not None:
        claims_data_input = uploaded_file.read().decode("utf-8")
        if st.sidebar.button("Process Uploaded Claims"):
            st.session_state['run_pipeline'] = True
            st.session_state['claims_data_input'] = claims_data_input
            st.session_state['input_type'] = 'json_data'

elif input_method == "Paste JSON Text":
    claims_data_input = st.sidebar.text_area("Paste claims JSON here:", height=300)
    if st.sidebar.button("Process Pasted Claims"):
        st.session_state['run_pipeline'] = True
        st.session_state['claims_data_input'] = claims_data_input
        st.session_state['input_type'] = 'json_data'

# Main area display
st.header("Pipeline Output")

if 'run_pipeline' in st.session_state and st.session_state['run_pipeline']:
    st.info("Processing claims... This may take a moment.")
    
    # Capture stdout/stderr to display in Streamlit
    old_stdout = sys.stdout
    redirected_output = io.StringIO()
    sys.stdout = redirected_output

    try:
        if st.session_state['input_type'] == 'prompt':
            final_report_markdown = run_claims_pipeline(st.session_state['claims_prompt'])
        else: # json_data
            final_report_markdown = run_claims_pipeline(st.session_state['claims_data_input'])

        output_str = redirected_output.getvalue()
        sys.stdout = old_stdout # Restore stdout

        st.subheader("Console Output Log:")
        st.code(output_str, language='bash') # Display the raw console log

        st.subheader("🚀 Final Audit Summary Report:")
        st.markdown(final_report_markdown)

        # Display individual claim routing from file
        if os.path.exists('routing_output.json'):
            with open('routing_output.json', 'r', encoding='utf-8') as f:
                routed_claims = json.load(f)
            st.subheader("Individual Claim Routing Decisions:")
            st.dataframe(routed_claims)
        
        st.success("Claims processing complete!")

    except Exception as e:
        output_str = redirected_output.getvalue()
        sys.stdout = old_stdout # Restore stdout
        st.error(f"An error occurred during processing: {e}")
        st.code(output_str, language='bash')
    
    st.session_state['run_pipeline'] = False # Reset for next run

st.markdown("---")
st.info("Check `crew_detailed_run.log`, `*.json`, and `*.md` files in your project directory for full details.")