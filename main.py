import asyncio
import os
import sys
from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Load environment variables from .env file
load_dotenv()

# Set GOOGLE_API_KEY from GEMINI_API_KEY if not already set (for LiteLLM compatibility)
if not os.getenv('GOOGLE_API_KEY') and os.getenv('GEMINI_API_KEY'):
    os.environ['GOOGLE_API_KEY'] = os.getenv('GEMINI_API_KEY')

# Disable Vertex AI if using API key authentication
if os.getenv('GOOGLE_API_KEY') and not os.getenv('GOOGLE_APPLICATION_CREDENTIALS'):
    os.environ['GOOGLE_GENAI_USE_VERTEXAI'] = 'False'

# Add the 'agents' directory to the Python path so that local agent modules can be found.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'agents')))

# Add necessary paths to sys.path



from agents.orchestrator.orchestrator_agent import create_orchestrator_agent
from agents.refactor.refactor_agent import create_refactor_agent
from agents.validation.validation_agent import create_validation_agent
from toon import encode, decode

# Import Toon utilities for better token optimization
try:
    from utils.toon_utils import format_for_llm, to_toon, from_toon
except ImportError:
    # Fallback if utils not available
    def format_for_llm(data, format_type="toon"):
        return encode(data) if format_type == "toon" else str(data)
    def to_toon(data):
        return encode(data)
    def from_toon(data):
        return decode(data)

# --- Main Migration Workflow ---
async def run_migration_workflow():
    print("--- Initializing Cloud Migration Agent System ---")

    # 1. Instantiate all agents
    refactor_agent_instance = create_refactor_agent()
    validation_agent_instance = create_validation_agent()
    
    # Orchestrator will have refactor and validation as sub-agents
    orchestrator_agent_instance = create_orchestrator_agent(
        sub_agents=[refactor_agent_instance, validation_agent_instance]
    )

    # Set up user and session IDs for the main interaction with the Orchestrator
    user_id = "migration_initiator"
    session_id = "migration_session_001"
    
    high_level_goal = "Migrate AWS DynamoDB Customer data to GCP Firestore with validation."
    print(f"\n--- Starting Orchestrator-driven Migration for Goal: {high_level_goal} ---")

    # Create a session service for the Orchestrator's interaction
    orchestrator_session_service = InMemorySessionService()
    # Use "agents" as app_name to match where agents are loaded from
    app_name = "agents"
    orchestrator_session = await orchestrator_session_service.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id
    )

    # Create a Runner for the Orchestrator agent
    orchestrator_runner = Runner(
        agent=orchestrator_agent_instance,
        app_name=app_name,
        session_service=orchestrator_session_service
    )

    # Send the high-level goal to the Orchestrator via the Runner
    user_message_content = types.Content(
        role='user', 
        parts=[types.Part(text=f"Please manage the migration project: {high_level_goal}")]
    )
    
    print("\n--- Orchestrator Runner initiated ---")
    orchestrator_final_response = ""
    async for event in orchestrator_runner.run_async(
        user_id=user_id, 
        session_id=session_id, 
        new_message=user_message_content
    ):
        # We can add more sophisticated event logging here if needed
        # This will show all events, including tool calls and sub-agent delegations.
        if event.content and event.content.parts:
            print(f"  [Event] {event.author}: {event.content.parts[0].text}")
        # elif event.tool_code_requests:
        #     for req in event.tool_code_requests:
        #         print(f"  [Event] Tool Code Request: {req.tool_name}({req.args})")
        elif event.tool_code_results:
            for res in event.tool_code_results:
                print(f"  [Event] Tool Code Result: {res.tool_name} -> {res.output}")
        elif event.escalate_requests:
            for req in event.escalate_requests:
                print(f"  [Event] Escalate Request: to {req.to_agent_name} with message: {req.message}")
        elif event.final_responses:
            for res in event.final_responses:
                print(f"  [Event] Final Response: {res.content.parts[0].text}")
                orchestrator_final_response = res.content.parts[0].text
        
        if event.is_final_response():
            # Already captured final response above. Break.
            break

    print(f"\n--- Orchestrator Final Response: {orchestrator_final_response} ---")
    print("\n--- Migration Workflow Completed (Orchestrator-driven) ---")
    
    # At this point, the Orchestrator (if well-prompted) would have used its tools
    # to create a plan, delegate to sub-agents, and update the plan.
    # The session state of the Orchestrator's runner would contain the plan.
    
    # Example of retrieving final state from Orchestrator's session (if output_key was set)
    try:
        final_orchestrator_session = await orchestrator_session_service.get_session(
            app_name=app_name,
            user_id=user_id,
            session_id=session_id
        )
        if final_orchestrator_session and hasattr(final_orchestrator_session, 'state') and final_orchestrator_session.state:
            print("\n--- Final Orchestrator Session State (e.g., Migration Plan): ---")
            # In a real scenario, the Orchestrator's prompt would ensure the final plan
            # is saved to the session state under a specific key.
            # For this demo, we'll just print whatever state is available.
            print(final_orchestrator_session.state)
        else:
            print("\n--- No final Orchestrator session state found. ---")
    except Exception as e:
        print(f"\n--- Could not retrieve session state: {e} ---")


if __name__ == '__main__':
    asyncio.run(run_migration_workflow())
