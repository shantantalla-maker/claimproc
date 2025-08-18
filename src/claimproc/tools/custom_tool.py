import json
import pandas as pd
from crewai.tools import BaseTool
from typing import Type, List, Dict
from pydantic import BaseModel, Field

class ClaimTools:
    _MOCK_CPT_CODES = {"99285", "99213", "81002"}
    _MOCK_ICD_CODES = {"M54.5", "J06.9", "I10"}
    _MOCK_MEMBERS = {
        "MBR001": {"eligible": True, "details": "Active policy"},
        "MBR002": {"eligible": True, "details": "Active policy"},
        "MBR003": {"eligible": False, "details": "Inactive policy"}
    }
    _MOCK_AVERAGE_COSTS = {"99285": 500.0, "99213": 100.0, "81002": 50.0}

    @staticmethod
    def reset_mock_db():
        ClaimTools._MOCK_CLAIMS_DB = []
        print("\n Mock Claims Database RESET \n")

    @staticmethod
    def _read_claims_data_logic(claims_json_string: str) -> list:
        try:
            claims = json.loads(claims_json_string)
            print(f"Parsed {len(claims)} claims.")
            return claims
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON: {e}")
            return []

    @staticmethod
    def _categorize_claim_logic(claim: dict) -> str:
        claim_type = claim.get('claim_type', 'unknown').lower()
        return claim_type if claim_type in ['outpatient', 'inpatient', 'pharmacy'] else 'other'

    @staticmethod
    def _validate_procedure_code_logic(code: str) -> bool:
        return code in ClaimTools._MOCK_CPT_CODES

    @staticmethod
    def _validate_diagnosis_code_logic(code: str) -> bool:
        return code in ClaimTools._MOCK_ICD_CODES

    @staticmethod
    def _check_member_eligibility_logic(member_id: str) -> dict:
        member_info = ClaimTools._MOCK_MEMBERS.get(member_id, {"eligible": False, "details": "Member ID not found"})
        return {"eligible": member_info['eligible'], "reason": member_info['details']}

    @staticmethod
    def _get_average_cost_for_procedure_logic(procedure_code: str) -> float:
        return ClaimTools._MOCK_AVERAGE_COSTS.get(procedure_code, 0.0)

    @staticmethod
    def _generate_audit_report_logic(flagged_claims: List[Dict]) -> str:
        if not flagged_claims:
            return "## Audit Summary Report\n\nNo claims were flagged for audit."
        report_summary = "# Audit Summary Report \n\n"
        provider_grouping = {}
        anomaly_type_counts = {}
        for claim in flagged_claims:
            provider_id = claim.get('provider_id', 'Unknown Provider')
            anomaly_reason = claim.get('anomaly_reason', 'General Anomaly').replace('_', ' ').title()
            validation_status = claim.get('validation_status', 'N/A').replace('_', ' ').title()
            if provider_id not in provider_grouping:
                provider_grouping[provider_id] = []
            provider_grouping[provider_id].append(claim)
            if anomaly_reason and anomaly_reason not in ['None', 'Not Applicable']:
                for reason_part in anomaly_reason.split(', '):
                    anomaly_type_counts[reason_part] = anomaly_type_counts.get(reason_part, 0) + 1
            elif validation_status and validation_status != 'Valid':
                anomaly_type_counts[validation_status] = anomaly_type_counts.get(validation_status, 0) + 1
        report_summary += "## Grouped by Provider\n"
        for provider, claims in provider_grouping.items():
            report_summary += f"### 🧑‍⚕️ Provider ID: `{provider}`\n"
            for claim in claims:
                report_summary += (f"- **Claim ID**: `{claim['claim_id']}`\n"
                                   f"  - **Cost**: ${claim.get('cost', 'N/A')}\n"
                                   f"  - **Validation Status**: `{claim.get('validation_status', 'N/A')}`\n"
                                   f"  - **Flagged Reason(s)**: `{claim.get('anomaly_reason', 'N/A').replace('_', ' ').title()}`\n"
                                   f"  - **Anomaly Explanation**: {claim.get('anomaly_explanation', 'N/A')}\n\n")
            report_summary += "---\n\n"
        report_summary += "## Anomaly Type Summary\n"
        for anomaly_type, count in sorted(anomaly_type_counts.items()):
            report_summary += f"- **{anomaly_type}**: {count} claim(s)\n"
        report_summary += "\n--- \n*This report highlights potential issues for further review by human auditors.*"
        return report_summary


class ReadClaimsInput(BaseModel):
    claims_json_string: str = Field(..., description="A JSON string containing a list of claim dictionaries.")

class ReadClaimsTool(BaseTool):
    name: str = "ReadClaimsTool"
    description: str = "Reads and parses claim data from a JSON string input."
    args_schema: Type[BaseModel] = ReadClaimsInput
    def _run(self, claims_json_string: str) -> List[Dict]:
        return ClaimTools._read_claims_data_logic(claims_json_string)


class CategorizeClaimInput(BaseModel):
    claim: Dict = Field(..., description="The claim dictionary to be categorized.")

class CategorizeClaimTool(BaseTool):
    name: str = "CategorizeClaimTool"
    description: str = "Categorizes a single claim."
    args_schema: Type[BaseModel] = CategorizeClaimInput
    def _run(self, claim: Dict) -> str:
        return ClaimTools._categorize_claim_logic(claim)


class ValidateProcedureCodeInput(BaseModel):
    code: str = Field(..., description="The CPT procedure code to validate.")

class ValidateProcedureCodeTool(BaseTool):
    name: str = "ValidateProcedureCodeTool"
    description: str = "Validates a CPT procedure code."
    args_schema: Type[BaseModel] = ValidateProcedureCodeInput
    def _run(self, code: str) -> bool:
        return ClaimTools._validate_procedure_code_logic(code)


class ValidateDiagnosisCodeInput(BaseModel):
    code: str = Field(..., description="The ICD diagnosis code to validate.")

class ValidateDiagnosisCodeTool(BaseTool):
    name: str = "ValidateDiagnosisCodeTool"
    description: str = "Validates an ICD diagnosis code."
    args_schema: Type[BaseModel] = ValidateDiagnosisCodeInput
    def _run(self, code: str) -> bool:
        return ClaimTools._validate_diagnosis_code_logic(code)


class CheckMemberEligibilityInput(BaseModel):
    member_id: str = Field(..., description="The ID of the member to check eligibility for.")

class CheckMemberEligibilityTool(BaseTool):
    name: str = "CheckMemberEligibilityTool"
    description: str = "Checks a member's eligibility."
    args_schema: Type[BaseModel] = CheckMemberEligibilityInput
    def _run(self, member_id: str) -> Dict:
        return ClaimTools._check_member_eligibility_logic(member_id)


class GetAverageCostForProcedureInput(BaseModel):
    procedure_code: str = Field(..., description="The procedure code to retrieve the average cost for.")

class GetAverageCostTool(BaseTool):
    name: str = "GetAverageCostTool"
    description: str = "Retrieves the average cost for a procedure code."
    args_schema: Type[BaseModel] = GetAverageCostForProcedureInput
    def _run(self, procedure_code: str) -> float:
        return ClaimTools._get_average_cost_for_procedure_logic(procedure_code)


class GenerateAuditReportInput(BaseModel):
    flagged_claims: List[Dict] = Field(..., description="A list of claim dictionaries flagged for audit.")

class GenerateAuditReportTool(BaseTool):
    name: str = "GenerateAuditReportTool"
    description: str = "Generates a markdown summary report of flagged claims."
    args_schema: Type[BaseModel] = GenerateAuditReportInput
    def _run(self, flagged_claims: List[Dict]) -> str:
        return ClaimTools._generate_audit_report_logic(flagged_claims)
