import os
import json
from dotenv import load_dotenv

# No CrewAI or LLM imports here, as we are bypassing them
# from .crew import ClaimsProcessingCrew # REMOVED
from .tools.custom_tool import ClaimTools # Only need ClaimTools for reset and audit report logic

load_dotenv()

def run_claims_pipeline(claims_data_json_string: str):
    """
    Runs a static demo of the Healthcare Claims Processing system.
    It bypasses CrewAI and LLM calls, directly generating a mock audit report.
    """
    print("\n" + "="*80)
    print("🚀 Starting Healthcare Claims Processing (STATIC DEMO MODE) 🚀")
    print("================================================================================\n")

    ClaimTools.reset_mock_db()

    # --- SIMULATE PROCESSED CLAIMS DATA (STATIC MOCK) ---
    # This data represents what would have been the output of the full pipeline
    # if it had run and flagged claims.
    mock_flagged_claims = [
        {
            "claim_id": "MOCK003",
            "member_id": "MBR001",
            "provider_id": "PRV002",
            "procedure_code": "INVALID_CPT",
            "diagnosis_code": "M54.5",
            "cost": 300,
            "date_of_service": "2025-07-17",
            "claim_type": "inpatient",
            "category": "inpatient",
            "initial_status": "parsed",
            "validation_status": "invalid_procedure_code",
            "validation_reason": "Invalid CPT code 'INVALID_CPT'.",
            "anomaly_score": 0,
            "anomaly_reason": "not_applicable",
            "anomaly_explanation": "N/A",
            "final_routing": "audit"
        },
        {
            "claim_id": "MOCK004",
            "member_id": "MBR003", # Ineligible member
            "provider_id": "PRV003",
            "procedure_code": "99213",
            "diagnosis_code": "J06.9",
            "cost": 100,
            "date_of_service": "2025-07-18",
            "claim_type": "pharmacy",
            "category": "pharmacy",
            "initial_status": "parsed",
            "validation_status": "ineligible_member",
            "validation_reason": "Member MBR003 is ineligible: Inactive policy.",
            "anomaly_score": 0,
            "anomaly_reason": "not_applicable",
            "anomaly_explanation": "N/A",
            "final_routing": "audit"
        },
        {
            "claim_id": "MOCK007_HIGH_COST", # Example of a claim that would be flagged for high cost
            "member_id": "MBR004",
            "provider_id": "PRV004",
            "procedure_code": "99213", # Avg cost 100
            "diagnosis_code": "M54.5",
            "cost": 350, # 3.5x average
            "date_of_service": "2025-07-20",
            "claim_type": "outpatient",
            "category": "outpatient",
            "initial_status": "parsed",
            "validation_status": "valid",
            "validation_reason": "N/A",
            "anomaly_score": 80,
            "anomaly_reason": "high_cost",
            "anomaly_explanation": "Claim cost ($350) for procedure 99213 is significantly higher (3.5x) than the average expected cost ($100), exceeding the 3x threshold.",
            "final_routing": "audit"
        }
    ]
    
    # Also create a mock routing_output.json for the display logic
    mock_routing_output = [
        {"claim_id": "CLM001", "final_routing": "approved", "validation_reason": "N/A", "anomaly_reason": "none"},
        {"claim_id": "CLM002", "final_routing": "approved", "validation_reason": "N/A", "anomaly_reason": "none"},
        mock_flagged_claims[0],
        mock_flagged_claims[1],
        {"claim_id": "CLM005", "final_routing": "approved", "validation_reason": "N/A", "anomaly_reason": "none"}, # Assuming it's approved in this static demo
        {"claim_id": "CLM006", "final_routing": "approved", "validation_reason": "N/A", "anomaly_reason": "none"},
        mock_flagged_claims[2],
        {"claim_id": "CLM008", "final_routing": "approved", "validation_reason": "N/A", "anomaly_reason": "none"},
    ]

    # Save mock_routing_output to a file so Streamlit/FastAPI can read it
    with open('routing_output.json', 'w', encoding='utf-8') as f:
        json.dump(mock_routing_output, f, indent=2)


    print("--- Generating Static Audit Report ---")
    # Directly call the logic for generating the audit report
    result_markdown_report = ClaimTools._generate_audit_report_logic(mock_flagged_claims)

    print("\n" + "="*80)
    print("✅ Static Demo Pipeline Finished! ✅")
    print("================================================================================\n")

    print("\n--- Processing Final Routing Decisions for Display (from routing_output.json) ---")
    try:
        # Read from the mock routing_output.json we just saved
        with open('routing_output.json', 'r', encoding='utf-8') as f:
            routed_claims_data = json.load(f)
        for claim in routed_claims_data:
            claim_id = claim.get('claim_id', 'N/A')
            final_routing = claim.get('final_routing', 'unknown')
            
            display_reasons = []
            if claim.get('validation_reason') and claim['validation_reason'] != 'N/A':
                display_reasons.append(claim['validation_reason'])
            if claim.get('anomaly_reason') and claim['anomaly_reason'] not in ['none', 'not_applicable', 'N/A']:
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


    print("\n--- FINAL AUDIT SUMMARY REPORT (STATIC) ---\n")
    print(result_markdown_report)
    print("\n--- End of Report ------\n")

    print("\n--- Review Output Files (if any) for Details ---")
    # No dynamic JSON files generated in this mode.
    print(f"The full run log (console output) is available at 'crew_detailed_run.log' (if Streamlit/FastAPI is used).")
    print("\n" + "="*80)

if __name__ == "__main__":
    # Static claims data (will be ignored, but passed as argument)
    static_claims_json = "[]" # No actual processing from this, just to satisfy function signature
    run_claims_pipeline(static_claims_json)