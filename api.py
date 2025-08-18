from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel, Field
import uvicorn
import json
import asyncio
import io
import sys
import os

# Import your claims processing logic
from .src.claimproc.main import run_claims_pipeline # Import the function

app = FastAPI(title="Claims Processing API", description="API for Multi-Agent Claims Triage System")

class ClaimsProcessRequest(BaseModel):
    claims_data_json: str = Field(None, description="Optional: Raw JSON string of claims data to process.")
    claims_prompt: str = Field(None, description="Optional: Natural language prompt for AI to generate claims.")

@app.post("/process_claims/")
async def process_claims_endpoint(request: ClaimsProcessRequest):
    """
    Processes claims data using the CrewAI pipeline.
    Accepts either raw JSON string or a prompt for AI generation.
    """
    if request.claims_data_json and request.claims_prompt:
        raise HTTPException(status_code=400, detail="Provide either claims_data_json OR claims_prompt, not both.")
    elif not request.claims_data_json and not request.claims_prompt:
        raise HTTPException(status_code=400, detail="Claims data or prompt is required.")

    claims_input = request.claims_data_json if request.claims_data_json else request.claims_prompt
    input_type_is_prompt = bool(request.claims_prompt)

    # To capture console output from run_claims_pipeline
    old_stdout = sys.stdout
    redirected_output = io.StringIO()
    sys.stdout = redirected_output

    try:
        # Run the CrewAI pipeline synchronously in an asyncio context
        final_report_markdown = await asyncio.to_thread(run_claims_pipeline, claims_input)

        # Restore stdout
        sys.stdout = old_stdout
        console_log = redirected_output.getvalue()

        # Read results from the output JSON files
        processed_results = {}
        if os.path.exists('routing_output.json'):
            with open('routing_output.json', 'r', encoding='utf-8') as f:
                processed_results['routed_claims'] = json.load(f)
        if os.path.exists('audit_summary.md'):
            with open('audit_summary.md', 'r', encoding='utf-8') as f:
                processed_results['audit_report_markdown'] = f.read()
        if os.path.exists('generated_claims.json') and input_type_is_prompt:
            with open('generated_claims.json', 'r', encoding='utf-8') as f:
                processed_results['ai_generated_claims_data'] = json.load(f)


        return {
            "status": "success",
            "message": "Claims processing initiated by CrewAI pipeline.",
            "input_type": "prompt" if input_type_is_prompt else "json_data",
            "initial_claims_input": claims_input,
            "final_audit_report_markdown": final_report_markdown,
            "processed_results_from_files": processed_results,
            "console_log": console_log
        }
    except Exception as e:
        sys.stdout = old_stdout # Restore stdout on error
        console_log = redirected_output.getvalue()
        raise HTTPException(status_code=500, detail=f"Claims processing failed: {str(e)}\nConsole Log:\n{console_log}")

# To run this API:
# 1. cd C:\Users\n.jampala\Desktop\Hack\CLAIMPROC
# 2. .\venv\Scripts\activate
# 3. uvicorn src.claimproc.api:app --reload --port 8000