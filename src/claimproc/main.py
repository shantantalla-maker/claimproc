import os
import json
from dotenv import load_dotenv

from .crew import ClaimsProcessingCrew
from .tools.custom_tool import ClaimTools

load_dotenv()

def run_claims_pipeline(initial_claims_prompt: str): # Accepts a prompt string now
    """
    Orchestrates and runs the Healthcare Claims Processing CrewAI Pipeline.
    Args:
        initial_claims_prompt (str): A natural language prompt for the AI to generate claims.
    """
    print("\n" + "="*80)
    print("🚀 Starting Healthcare Claims Processing CrewAI Pipeline 🚀")
    print("="*80 + "\n")

    ClaimTools.reset_mock_db()

    claims_crew_builder = ClaimsProcessingCrew()
    claims_crew = claims_crew_builder.create_crew()

    print("\n" + "="*80)
    print("Crew Initialization Complete. Kicking Off The Process...")
    print(f"Generating claims data based on prompt: '{initial_claims_prompt}'")
    print("================================================================================\n")

    # Pass the prompt to the FIRST task in tasks.yaml
    result_markdown_report = claims_crew.kickoff(inputs={'initial_claims_prompt': initial_claims_prompt})

    print("\n" + "="*80)
    print("✅ Claims Processing Pipeline Finished! ✅")
    print("="*80 + "\n")

    print("\n--- Processing Final Routing Decisions for Display (from routing_output.json) ---")
    try:
        with open('routing_output.json', 'r', encoding='utf-8') as f:
            routed_claims_data = json.load(f)
        for claim in routed_claims_data:
            claim_id = claim.get('claim_id', 'N/A')
            final_routing = claim.get('final_routing', 'unknown')
            
            display_reasons = []
            if claim.get('validation_reason') and claim['validation_reason'] != 'N/A':
                display_reasons.append(claim['validation_reason'])
            if claim.get('anomaly_reason') and claim['anomaly_reason'] not in ['none', 'not_applicable']:
                display_reasons.append(claim['anomaly_reason'])

            reason_str = ", ".join(display_reasons) if display_reasons else "No specific flags."

            if final_routing == 'approved':
                print(f"✅ --- Claim '{claim_id}' ROUTED TO APPROVED QUEUE. ({reason_str}) --- ✅")
            elif final_routing == 'audit':
                print(f"🚩 --- Claim '{claim_id}' FLAGGED AND ROUTED TO AUDIT QUEUE. Reason(s): {reason_str} --- 🚩")
            else:
                print(f"❔ --- Claim '{claim_id}' Routing Status: {final_routing}. (Reasons: {reason_str}) --- ❔")

    except FileNotFoundError:
        print("Could not find 'routing_output.json'. Routing messages for individual claims will not be displayed here.")
    except json.JSONDecodeError:
        print("Error decoding 'routing_output.json'. It might be malformed.")
    print("--- End of Individual Routing Decisions Display ---")


    print("\n--- FINAL AUDIT SUMMARY REPORT ---\n")
    print(result_markdown_report)
    print("\n--- End of Report ------\n")

    print("\n--- Review Output Files for Detailed Steps ---")
    print(f"Check '{os.path.abspath('generated_claims.json')}' for the initial AI-generated claims.")
    print(f"Check '{os.path.abspath('intake_output.json')}' for initial parsing.")
    print(f"Check '{os.path.abspath('validation_output.json')}' for validation results.")
    print(f"Check '{os.path.abspath('anomaly_output.json')}' for anomaly detection results.")
    print(f"Check '{os.path.abspath('explanation_output.json')}' for LLM explanations.")
    print(f"Check '{os.path.abspath('routing_output.json')}' for final routing decisions.")
    print(f"The full run log is available at '{os.path.abspath('crew_detailed_run.log')}'")
    print("\n" + "="*80)

if __name__ == "__main__":
    prompt_for_claims = "Generate 8 diverse healthcare claims for August 2025, including some outpatient, some inpatient, one with an invalid CPT code 'XYZ123', one for member MBR003, and one high-cost claim for procedure 99285."
    run_claims_pipeline(prompt_for_claims)