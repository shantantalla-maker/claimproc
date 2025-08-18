import os
import yaml
from typing import List
from crewai import Agent, Task, Crew, Process
from langchain_openai import ChatOpenAI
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
        self.llm = ChatOpenAI(model=os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini"),
                              base_url=os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1"),
                              temperature=0.0)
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
        with open(self.agents_config_path, 'r') as f:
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
                        print(f"Warning: Tool '{tool_name}' specified for agent '{agent_config['role']}' not found. Skipping.")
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
        with open(self.tasks_config_path, 'r') as f:
            tasks_data = yaml.safe_load(f)
        tasks_list = []
        agent_instances = {agent.role: agent for agent in self.agents}
        task_objects_by_name = {}
        for task_config in tasks_data:
            task_name = task_config['task_name']
            task_agent = agent_instances.get(task_config['agent'])
            if not task_agent:
                raise ValueError(f"Agent '{task_config['agent']}' for task '{task_name}' not found.")
            task_obj = Task(
                description=task_config['description'],
                expected_output=task_config['expected_output'],
                agent=task_agent,
                output_file=task_config.get('output_file')
            )
            task_objects_by_name[task_name] = task_obj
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
