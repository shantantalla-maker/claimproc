import os
import yaml
from typing import List, Type, Dict, Any # Ensure Type, List, Dict, Any are imported
from crewai import Agent, Task, Crew, Process
# No more langchain_google_genai (for this local-only version)
from dotenv import load_dotenv

# Import the base LLM class from langchain
from langchain_core.language_models import BaseChatModel
# Also need to import AIMessage and HumanMessage for the mock LLM if it uses messages
from langchain_core.messages import AIMessage, HumanMessage

# Ensure all specific tool classes are imported by name
from .tools.custom_tool import (
    ClaimTools,
    ReadClaimsTool,
    CategorizeClaimTool,
    ValidateProcedureCodeTool,
    ValidateDiagnosisCodeTool,
    CheckMemberEligibilityTool,
    GetAverageCostTool,
    GenerateAuditReportTool
)

load_dotenv() # Ensure .env is loaded

# --- Custom Mock LLM Class ---
class MockLLM(BaseChatModel):
    """
    A simple mock LLM that returns pre-defined responses for testing.
    It does NOT make any external API calls.
    """
    # FIX: Add model_name attribute to satisfy CrewAI's internal checks
    model_name: str = "mock-gemini-pro-model" # Provide a dummy model name

    def __init__(self, response_text: str = "Mock LLM response."):
        super().__init__()
        self._response_text = response_text

    @property
    def _llm_type(self) -> str:
        return "mock"

    def invoke(self, input: str, config=None):
        # This is for direct .invoke() calls
        return self._response_text

    def _generate(self, messages: List[List[str]], stop: List[str] | None = None, **kwargs) -> Any: # Update type hints for messages
        # This method is often called by LangChain's internal logic.
        # We need to return a structure that mimics a chat completion response,
        # especially for the initial JSON generation task.

        # For the initial claims generation task, return a mock JSON string.
        # For other tasks requiring LLM thought (like anomaly explanation), return a generic response.
        mock_json_claims = """
[
 {
   "claim_id": "MOCK001", "member_id": "MBR001", "provider_id": "PRV001", "procedure_code": "99285", "diagnosis_code": "M54.5", "cost": 1200, "date_of_service": "2025-08-01", "claim_type": "outpatient"
 },
 {
   "claim_id": "MOCK002", "member_id": "MBR002", "provider_id": "PRV001", "procedure_code": "99285", "diagnosis_code": "M54.5", "cost": 400, "date_of_service": "2025-08-02", "claim_type": "outpatient"
 },
 {
   "claim_id": "MOCK003", "member_id": "MBR001", "provider_id": "PRV002", "procedure_code": "INVALID_CPT", "diagnosis_code": "M54.5", "cost": 300, "date_of_service": "2025-08-03", "claim_type": "inpatient"
 },
 {
   "claim_id": "MOCK004", "member_id": "MBR003", "provider_id": "PRV003", "procedure_code": "99213", "diagnosis_code": "J06.9", "cost": 100, "date_of_service": "2025-08-04", "claim_type": "pharmacy"
 }
]
"""
        # Example of how LangChain's Chat Models expect response in _generate
        from langchain_core.outputs import ChatGeneration, LLMResult, Generation
        from langchain_core.messages import AIMessage # Ensure AIMessage is imported

        # If the prompt suggests JSON generation, return mock JSON
        last_message_content = ""
        if messages and isinstance(messages[-1], List) and messages[-1]:
            last_message_content = str(messages[-1][-1])
        elif messages and hasattr(messages[-1], 'content'): # For AIMessage/HumanMessage objects
             last_message_content = messages[-1].content


        if "json string" in last_message_content.lower() or "generate 8 diverse claims" in last_message_content.lower():
            response_content = f"```json\n{mock_json_claims}\n```"
        else:
            response_content = self._response_text # Fallback for other LLM calls (e.g., agent reasoning)


        chat_generation = ChatGeneration(message=AIMessage(content=response_content))
        llm_result = LLMResult(generations=[[chat_generation]]) # It expects a list of lists of generations
        return llm_result

    def get_num_tokens(self, text: str) -> int:
        return len(text.split())

    # Ensure all abstract methods from BaseChatModel are implemented,
    # or ensure they are not called by CrewAI's flow.
    # _generate_messages is typically implemented by BaseChatModel itself from _generate,
    # but some versions might require explicit override if _generate is too simple.
    # For now, let's ensure _generate is robust.

# --- End Mock LLM Class ---

class ClaimsProcessingCrew:
    def __init__(self):
        # Clear any LLM API key env vars to avoid conflicts
        os.environ.pop("OPENAI_API_KEY", None)
        os.environ.pop("OPENAI_API_BASE", None)
        os.environ.pop("OPENAI_ORG_ID", None)
        os.environ.pop("LITELLM_MODEL", None) # Clear any direct litellm model setting
        os.environ.pop("GOOGLE_API_KEY", None) # Clear Google API key
        os.environ.pop("GEMINI_API_KEY", None) # Clear Gemini API key

        # Instantiate the Mock LLM
        self.llm = MockLLM(response_text="Agent's thought process or explanation by MockLLM.")

        # Define custom tools
        self.custom_tools = [
            ReadClaimsTool(),
            CategorizeClaimTool(),
            ValidateProcedureCodeTool(),
            ValidateDiagnosisCodeTool(),
            CheckMemberEligibilityTool(),
            GetAverageCostTool(),
            GenerateAuditReportTool()
        ]

        self.agents_config_path = 'src/claimproc/config/agents.yaml'
        self.tasks_config_path = 'src/claimproc/config/tasks.yaml'

        self.agents = self._load_agents_from_yaml()
        self.tasks = self._load_tasks_from_yaml()

    def _load_agents_from_yaml(self) -> List[Agent]:
        with open(self.agents_config_path, "r", encoding="utf-8") as f:
            agents_data = yaml.safe_load(f)

        agents_list = []
        tool_instances = {tool.name: tool for tool in self.custom_tools}

        for agent_config in agents_data:
            agent_tools = []
            if 'tools' in agent_config and agent_config['tools']:
                for tool_name in agent_config['tools']:
                    if tool_name in tool_instances:
                        agent_tools.append(tool_instances[tool_name])
                    else:
                        print(f"Warning: Tool '{tool_name}' for agent '{agent_config['role']}' not found. Skipping.")

            agents_list.append(Agent(
                role=agent_config['role'],
                goal=agent_config['goal'],
                backstory=agent_config['backstory'],
                verbose=agent_config.get('verbose', False),
                allow_delegation=agent_config.get('allow_delegation', False),
                llm=self.llm,
                tools=agent_tools
            ))
        return agents_list

    def _load_tasks_from_yaml(self) -> List[Task]:
        with open(self.tasks_config_path, "r", encoding="utf-8") as f:
            tasks_data = yaml.safe_load(f)

        tasks_list = []
        agent_instances = {agent.role: agent for agent in self.agents}

        for task_config in tasks_data:
            task_name = task_config['task_name']
            task_agent_role = task_config['agent']

            task_agent = agent_instances.get(task_agent_role)
            if not task_agent:
                raise ValueError(f"Agent '{task_agent_role}' for task '{task_name}' not found. Please check agents.yaml and ensure agent roles match.")

            task_obj = Task(
                description=task_config['description'],
                expected_output=task_config['expected_output'],
                agent=task_agent,
                output_file=task_config.get('output_file')
            )
            tasks_list.append(task_obj)

        return tasks_list

    def create_crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            tools=self.custom_tools,
            llm=self.llm,
            verbose=True,
            process=Process.sequential,
            output_log_file='crew_detailed_run.log',
            full_output=True
        )