from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import uvicorn
import json
import asyncio
import io
import sys
import os

# Import your claims processing logic
from .src.claimproc.main import run_claims_pipeline

app = FastAPI(title="Claims Processing API (Static Demo)", description="API for Multi-Agent Claims Triage System (Local Mock Mode)")

class ClaimsProcessRequest(BaseModel):
    claims_data_json: str = Field(..., description="Raw JSON string of claims data (ignored in static demo mode).")

@app.post("/process_claims/")
async def process_claims_endpoint(request: ClaimsProcessRequest):
    """
    Runs a static demo of the claims processing pipeline via API.
    It bypasses CrewAI and LLM calls, directly generating a mock audit report.
    """
    # claims_input from request is ignored in this static demo,
    # but the run_claims_pipeline expects a string argument.
    claims_input = request.claims_data_json 

    # To capture console output from run_claims_pipeline
    old_stdout = sys.stdout
    redirected_output = io.StringIO()
    sys.stdout = redirected_output

    try:
        # Call the static demo function
        final_report_markdown = await asyncio.to_thread(run_claims_pipeline, claims_input)

        # Restore stdout
        sys.stdout = old_stdout
        console_log = redirected_output.getvalue()

        # Read results from the mock output files
        processed_results = {}
        if os.path.exists('routing_output.json'):
            with open('routing_output.json', 'r', encoding='utf-8') as f:
                processed_results['routed_claims'] = json.load(f)
        if os.path.exists('audit_summary.md'):
            with open('audit_summary.md', 'r', encoding='utf-8') as f:
                processed_results['audit_report_markdown'] = f.read()

        return {
            "status": "success",
            "message": "Claims processing initiated (Static Demo Mode).",
            "input_type": "json_data",
            "initial_claims_input_received": claims_input,
            "final_audit_report_markdown": final_report_markdown,
            "processed_results_from_files": processed_results, # Contains mock routed_claims
            "console_log": console_log
        }
    except Exception as e:
        sys.stdout = old_stdout # Restore stdout on error
        console_log = redirected_output.getvalue()
        raise HTTPException(status_code=500, detail=f"Static demo processing failed: {str(e)}\nConsole Log:\n{console_log}")

# To run this API:
# 1. cd C:\Users\n.jampala\Desktop\Hack\CLAIMPROC
# 2. .\venv\Scripts\activate
# 3. uvicorn src.claimproc.api:app --reload --port 8000