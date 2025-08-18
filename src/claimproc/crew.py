import os
import yaml
from typing import List
from crewai import Agent, Task, Crew, Process
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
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

load_dotenv()

class ClaimsProcessingCrew:
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv("GOOGLE_MODEL_NAME", "gemini-pro"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.0,
            provider="google",  
            convert_system_message_to_human=True
        )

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
                raise ValueError(f"Agent '{task_agent_role}' for task '{task_name}' not found.")
            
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
