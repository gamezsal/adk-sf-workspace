# --------------------------------------------------------------
# adk_sf_agent/agent.py
# --------------------------------------------------------------
# A Salesforce‑CRM assistant that:
#   • Loads its configuration from a .env file
#   • Authenticates via Composio (creates a Tool‑Router session)
#   • Requests the Salesforce toolkit explicitly
#   • Retrieves the MCP endpoint (URL + auth headers) from the session
#   • Wraps that endpoint with ADK's McpToolset
#   • Uses Gemini with safe model options and exponential‑backoff retry
#   • Exposes CRUD & architecture guidance via a Gemini model
# --------------------------------------------------------------

import os
import time
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv

# ------------------------------------------------------------------
# ADK imports
# ------------------------------------------------------------------
from google.adk.agents.llm_agent import LlmAgent
from google.adk.planners import BuiltInPlanner
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
# Assuming StreamableHTTP is available in your ADK version's session manager path
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams

from composio import Composio
from google.api_core.exceptions import ResourceExhausted

# ------------------------------------------------------------------
# Load .env (located next to this file)
# ------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
dotenv_path = BASE_DIR / ".env"
load_dotenv(dotenv_path)

# ------------------------------------------------------------------
# DEBUG – confirm environment variables are loaded (optional)
# ------------------------------------------------------------------
print("=== DEBUG ENV ===")
print("COMPOSIO_API_KEY :", os.getenv("COMPOSIO_API_KEY"))
print("COMPOSIO_USER_ID :", os.getenv("COMPOSIO_USER_ID"))
print("==================")

# ------------------------------------------------------------------
# Initialise a Composio session (login / connection flow)
# ------------------------------------------------------------------
#from composio import Composio

composio_client = Composio(api_key=os.getenv("COMPOSIO_API_KEY"))

# This call blocks until the user finishes the Salesforce OAuth consent flow.
# We also request the "salesforce" toolkit so the MCP server knows which tools to expose.

session = composio_client.create(
    user_id=os.getenv("COMPOSIO_USER_ID"),
    manage_connections={"wait_for_connections": True},
    toolkits=["salesforce"],
)

# ------------------------------------------------------------------
# Obtain the MCP URL and authentication headers
# ------------------------------------------------------------------
mcp_url = session.mcp.url
mcp_headers = session.mcp.headers  # May be empty if no auth needed

# Optional: Add a debug print if you ever need to troubleshoot connection issues
print(f"Connecting to MCP at: {mcp_url}")

# ------------------------------------------------------------------
# Build the connection‑parameter object for ADK's McpToolset
# ------------------------------------------------------------------
# --- EFFICIENCY 2: Secure Tool Filter ---
# Expose only the precise CRUD tools required, saving tokens and preventing dangerous actions.
# Secure Tool Filter using exact Composio programmatic names

mcp_toolset = McpToolset(
    connection_params=StreamableHTTPConnectionParams(
        url=mcp_url,
        headers=mcp_headers,
    ),
    tool_filter=[
        'SALESFORCE_RUN_SOQL_QUERY',      # Use this for contact searches
        'SALESFORCE_LIST_ACCOUNTS',       
        'SALESFORCE_UPDATE_ACCOUNT',      
        'SALESFORCE_CREATE_OPPORTUNITY',  
        'SALESFORCE_DELETE_OPPORTUNITY'   
    ] 
)


# ------------------------------------------------------------------
# Build the LLM agent with safe model options
# ------------------------------------------------------------------
root_agent = LlmAgent(
    model="gemini-2.5-flash",
    name="salesforce_assistant", 
    description="An agent that helps manage Salesforce CRM data and provides architectural guidance.",
    instruction="""
You are a Salesforce CRM Assistant. You help users manage Salesforce data and provide architectural guidance.

AVAILABLE TOOLS:
- salesforce_run_soql_query: Search/query any Salesforce data
- salesforce_list_accounts: List accounts
- salesforce_update_account: Update accounts  
- salesforce_create_opportunity: Create opportunities
- salesforce_delete_opportunity: Delete opportunities

CRITICAL RULES:
1. When calling tools, you MUST use the exact lowercase programmatic names listed above.
2. Call the tool directly using standard function calling.
3. For searches: Use salesforce_run_soql_query with proper SOQL syntax.
4. For creates/updates: Ask the user for required fields first.
5. For deletes: Confirm intent before proceeding.
6. Present results in a clear, organized format with record IDs.
7. For errors: Explain clearly and suggest alternatives.
8. For architecture questions: Provide advice without calling data tools.

""",

    tools=[mcp_toolset],
    # --- EFFICIENCY 3: Built-in Planner ---
    # Enhances reasoning for architectural guidance questions.
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            include_thoughts=True, 
            thinking_budget=1024,
        ),
    ),

    # --- EFFICIENCY 4: Configured Output Settings ---
    # Reduces token usage and improves consistency for structured data tasks.
    generate_content_config=types.GenerateContentConfig(
        max_output_tokens=512,  
        temperature=0.3,  #Lowered from 0.7 for more deterministic CRUD accuracy
    )
)
# ---Conversational Runner Loop ---
async def main():
    print("\n🟢 Salesforce Assistant ready. Type 'exit' to quit.\n")
    
    # Initialize the session service to maintain conversation history
    session_service = InMemorySessionService()
    active_session = await session_service.create_session(
        app_name='salesforce_app',
        user_id='user_1',
        session_id='session_1'
    )
    
    runner = Runner(
        agent=root_agent, 
        app_name='salesforce_app', 
        session_service=session_service
    )

    while True:
        user_input = input(">>> ")
        if user_input.strip().lower() in {"exit", "quit"}:
            print("👋 Bye!")
            break

        backoff = 1.0 
        max_attempts = 5
        
        for attempt in range(1, max_attempts + 1):
            try:
                new_message = types.Content(role='user', parts=[types.Part(text=user_input)])
                
                # Execute asynchronously with conversation memory tracking
                async for event in runner.run_async(
                    user_id='user_1',
                    session_id='session_1',
                    new_message=new_message
                ):
                    if event.is_final_response() and event.content and event.content.parts:
                        print("\nAssistant:", event.content.parts.text, "\n")
                break # Break retry loop on success
                
            except ResourceExhausted:
                if attempt == max_attempts:
                    print("\n⚠️ Agent error: Rate limit exceeded.\n")
                    break
                print(f"[⚠️] Throttled (attempt {attempt}/{max_attempts}); sleeping {backoff:.1f}s")
                time.sleep(backoff + random.uniform(0, 0.5))
                backoff = min(backoff * 2, 30) 
            except Exception as e:
                print(f"\n⚠️ Agent error: {e}\n")
                break

if __name__ == "__main__":
    asyncio.run(main())