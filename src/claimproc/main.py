import os
import json
from dotenv import load_dotenv

from .crew import ClaimsProcessingCrew
from .tools.custom_tool import ClaimTools

load_dotenv()

def run_claims_pipeline(claims_data_json: str):
    print("\n" + "="*80)
    print(" Starting Healthcare Claims Processing CrewAI ")
    print("="*80 + "\n")

    ClaimTools.reset_mock_db()
    claims_crew_builder = ClaimsProcessingCrew()
    claims_crew = claims_crew_builder.create_crew()

    print("\n" + "="*80)
    print("Crew Initialization Complete. Kicking Off The Process...")
    print("This may take a moment as agents process the claims...")
    print("="*80 + "\n")

    result_markdown_report = claims_crew.kickoff(inputs={'claims_json_string': claims_data_json})

    print("\n" + "="*80)
    print("✅ Claims Processing Pipeline Finished! ✅")
    print("="*80 + "\n")

    print("\n--- Processing Final Routing Decisions for Display (from routing_output.json) ---")
    try:
        with open('routing_output.json', 'r') as f:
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
    print(f"Check '{os.path.abspath('intake_output.json')}' for initial parsing.")
    print(f"Check '{os.path.abspath('validation_output.json')}' for validation results.")
    print(f"Check '{os.path.abspath('anomaly_output.json')}' for anomaly detection results.")
    print(f"Check '{os.path.abspath('explanation_output.json')}' for LLM explanations.")
    print(f"Check '{os.path.abspath('routing_output.json')}' for final routing decisions.")
    print(f"The full run log is available at '{os.path.abspath('crew_detailed_run.log')}'")
    print("\n" + "="*80)

if __name__ == "__main__":
    sample_claims_json = """
[
 {"claim_id": "CLM001", "member_id": "MBR001", "provider_id": "PRV001", "procedure_code": "99285", "diagnosis_code": "M54.5", "cost": 1200, "date_of_service": "2025-07-15", "claim_type": "outpatient"},
 {"claim_id": "CLM002", "member_id": "MBR002", "provider_id": "PRV001", "procedure_code": "99285", "diagnosis_code": "M54.5", "cost": 400, "date_of_service": "2025-07-16", "claim_type": "outpatient"},
 {"claim_id": "CLM003", "member_id": "MBR001", "provider_id": "PRV002", "procedure_code": "INVALID_CPT", "diagnosis_code": "M54.5", "cost": 300, "date_of_service": "2025-07-17", "claim_type": "inpatient"},
 {"claim_id": "CLM004", "member_id": "MBR003", "provider_id": "PRV003", "procedure_code": "99213", "diagnosis_code": "J06.9", "cost": 100, "date_of_service": "2025-07-18", "claim_type": "pharmacy"},
 {"claim_id": "CLM005", "member_id": "MBR002", "provider_id": "PRV001", "procedure_code": "99285", "diagnosis_code": "M54.5", "cost": 400, "date_of_service": "2025-07-17", "claim_type": "outpatient"},
 {"claim_id": "CLM006", "member_id": "MBR001", "provider_id": "PRV001", "procedure_code": "99213", "diagnosis_code": "I10", "cost": 120, "date_of_service": "2025-07-19", "claim_type": "outpatient"},
 {"claim_id": "CLM007", "member_id": "MBR004", "provider_id": "PRV004", "procedure_code": "99213", "diagnosis_code": "M54.5", "cost": 350, "date_of_service": "2025-07-20", "claim_type": "outpatient"},
 {"claim_id": "CLM008", "member_id": "MBR005", "procedure_code": "99213", "diagnosis_code": "M54.5", "cost": 100, "date_of_service": "2025-07-21", "claim_type": "outpatient"}
]
    """
    run_claims_pipeline(sample_claims_json)
