from __future__ import annotations

import asyncio
from textwrap import dedent
from typing import Any, Dict

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
import httpx
from openai.types.responses import (
    ResponseTextDeltaEvent,
    ResponseContentPartDoneEvent,
    ResponseOutputItemDoneEvent,
)# Import agent builders (async)

from agents import (
    MaxTurnsExceeded, Runner, RunConfig, handoff, set_default_openai_client, set_tracing_disabled, RunContextWrapper, Agent, Tool, Usage, RunHooks, ModelSettings)

from pydantic import BaseModel

from openai import AsyncOpenAI
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

import httpx
from NA_agents.news_agent import build_news_agent
from NA_agents.newsletter_agent import build_newsletter_agent
from NA_agents.orchestrator import build_orchestrator_agent
from NA_agents.web_search_agent import web_search_agent
from NA_agents.grouping_agent import build_grouping_agent


from NA_agents.planner_agent import build_planner_agent

import os

from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="NewsAggregator API")

# Add CORS middleware to allow frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3001", "http://127.0.0.1:3001"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global async clients
openai_client: AsyncOpenAI | None = None
http_client: httpx.AsyncClient | None = None

def client_setup():
    global openai_client, http_client
    if openai_client is None:
        # Load API key from environment variable
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set")
        openai_client = AsyncOpenAI(api_key=api_key)
        try:
            set_default_openai_client(openai_client)
        except Exception:
            pass
    if http_client is None:
        http_client = httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0))

@app.on_event("startup")
async def startup_event():
    """Initialize shared async clients on app startup."""
    global openai_client, http_client

    # Create Async OpenAI client; API key comes from env (OPENAI_API_KEY)
    openai_client = AsyncOpenAI()
    # Provide to the agents runtime (if supported)
    try:
        set_default_openai_client(openai_client)
    except Exception:
        # If the agents library expects a sync client, it will ignore this
        pass

    # Create a shared HTTP client for outbound calls/tools
    http_client = httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0))


@app.on_event("shutdown")
async def shutdown_event():
    """Close shared async clients on app shutdown."""
    global openai_client, http_client

    # Close httpx client
    try:
        if http_client:
            await http_client.aclose()
    finally:
        http_client = None

    # No explicit close needed for AsyncOpenAI; clear reference
    openai_client = None


# ============================================================================
# PYDANTIC MODELS FOR API REQUESTS
# ============================================================================

class SearchRequest(BaseModel):
    query: str

class NewsletterRequest(BaseModel):
    topic: str
    category: str = "all"
    days: int = 7


# ============================================================================
# STREAMING API ENDPOINTS
# ============================================================================

async def stream_vm_workflow(topic: str):
    """
    Generator that yields text chunks from the run_VM_workflow agent workflow.
    This uses the orchestrator-led multi-agent approach with augmented output.
    """
    client_setup()
    import json
    from datetime import datetime
    from openai.types.responses import (
        ResponseFunctionToolCall,
        ResponseContentPartDoneEvent,
    )
    
    # Inject today's date into the input
    today = datetime.now().astimezone().strftime("%B %d, %Y")
    enriched_input = f"Create a newsletter about: {topic}\n\n[System Note: Today's date is {today}. Use this date for all temporal queries and ensure articles are from recent days/weeks unless otherwise specified.]"

    # Track current agent to detect switches
    current_agent_name: str | None = None
    last_tool_call: str | None = None

    def describe_tool_call(tool_name: str, arguments: str) -> str:
        """Return a natural-language description of a tool call."""
        try:
            args = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError:
            args = {}

        if tool_name == "web_search_agent":
            query = args.get("input") or args.get("query") or ""
            if query:
                query_display = query.replace(" as of ", "").strip()[:100]
                return f"🔎 Searching for: {query_display}"
            return "🔎 Searching the web..."
        if "grouping" in tool_name.lower():
            return "📂 Organizing stories into sections..."
        if "newsletter" in tool_name.lower():
            return "📰 Generating formatted newsletter..."
        if "planner" in tool_name.lower():
            return "📝 Creating a structured plan..."
        if "orchestrator" in tool_name.lower():
            return "↩️ Returning control to orchestrator..."
        if "news" in tool_name.lower():
            return "📰 Gathering news articles..."
        return f"🛠️ {tool_name}"

    # Build agents
    planner_agent = build_planner_agent()
    newsletter_agent = build_newsletter_agent()
    grouping_agent = build_grouping_agent()
    
    news_agent = build_news_agent(
        tools=[
            web_search_agent.as_tool(
                tool_name="web_search_agent",
                tool_description="Use this agent to search for recent and relevant public news stories about the requested topic. It returns a list of stories " \
                "with headline, published date, source, and canonical link and 3-5 key points comprehensively summarizing the story.",
            ),
        #     grouping_agent.as_tool(
        #         tool_name="grouping_agent_tool",
        #         tool_description=dedent("""
        #         Purpose: Post-search consolidation for newsletter workflows.
        #         What this tool does:
        #         Organizes gathered web search items into logical subsections by topic/aspect.
        #         - Merges duplicates or near-duplicates into a single representative story.
        #         - Preserves original fields (headline, date, source, link, key points) without altering content.
        #         When to use:
        #         - Always after web_search_agent completes, before handing off to newsletter_generation_agent."""),
        #     )
        ],
        handoffs=[
            handoff(
                newsletter_agent,
                tool_name_override="newsletter_generation_agent",
                tool_description_override="Use this agent to generate a comprehensive newsletter based on the search results. This agent will handle the final newsletter generation after the search agent has completed its search and analysis.",
            )
        ],
    )


    orchestrator_agent = build_orchestrator_agent(
        tools=
        [planner_agent.as_tool(
        tool_name="planner_agent",
        tool_description=dedent("""Use this agent to create a structured plan or outline based on the user's request. 
        This agent helps in breaking down complex tasks into manageable" steps and provides a clear roadmap
        for execution. It is particularly useful for organizing information and ensuring all aspects of the user's request are addressed. 
        The input" to this agent must include the full, verbatim user query, the complete conversation context/history to date (including system,
        user, assistant, and tool messages), and the full list of tools and handoffs available to you in complete schema form."

            """)),],
        handoffs=[
            handoff(
                news_agent,
                tool_name_override="news_agent",
                tool_description_override=dedent("""
                Purpose: Gather recent and relevant public news on the user's requested topic.
                What this agent does:
                - Uses the web_search_agent tool to search reputable public sources.
                - Returns a structured list of articles including: headline, published date (yyyy-mm-dd), source, brief verbatim excerpt/summary, and canonical link.
                - After gathering, it may hand off to the newsletter_generation_agent to format the results into a newsletter when appropriate.
                When to hand off here:
                - The user asks to research or find recent news on a topic.
                - The plan indicates an external public web news search step is required before synthesis.
                Invocation:
                - Pass the user's topic verbatim and any relevant context from the plan.
                """
                )),
                handoff(
                newsletter_agent,
                tool_name_override="newsletter_agent",
                tool_description_override="""Use ONLY to synthesize a newsletter from EXISTING gathered articles in the chat history. 
                Does not perform research. Appropriate after Search/Research when the user asks to generate a newsletter from collected news stories or articles.
                """)])

    # Configure the runner
    def drop_reasoning_items(items: list[dict]) -> list[dict]:
        return [it for it in items if it.get("type") != "reasoning"]

    run_config = RunConfig(
        nest_handoff_history=False,
        handoff_history_mapper=drop_reasoning_items,
    )

    try:
        result = Runner.run_streamed(
            starting_agent=orchestrator_agent,
            input=enriched_input,
            max_turns=30,
            run_config=run_config,
        )
        
        async for event in result.stream_events():
            # Detect agent switch
            agent_obj = getattr(result, "current_agent", None) or getattr(result, "_current_agent", None)
            if agent_obj is not None:
                agent_name = agent_obj if isinstance(agent_obj, str) else getattr(agent_obj, "name", None)
                if agent_name and agent_name != current_agent_name:
                    current_agent_name = agent_name
                    yield f"\n\n🤖 **{current_agent_name}**\n\n"

            if event.type != "raw_response_event":
                continue

            data = event.data

            # Tool call descriptions
            if hasattr(data, "item") and hasattr(data.item, "name"):
                item = data.item
                tool_call_id = f"{item.name}_{getattr(item, 'arguments', '')[:50]}"
                if tool_call_id != last_tool_call:
                    last_tool_call = tool_call_id
                    yield f"\n{describe_tool_call(item.name, getattr(item, 'arguments', ''))}\n"

            # Stream incremental text deltas
            if isinstance(data, ResponseTextDeltaEvent):
                delta_text = data.delta
                if delta_text and len(delta_text) < 500:
                    yield delta_text
                continue

            # Handle completed content parts (newsletter output)
            if isinstance(data, ResponseContentPartDoneEvent):
                part = getattr(data, "part", None)
                if part and getattr(part, "type", None) in ("output_text", "text"):
                    text = getattr(part, "text", None)
                    if text:
                        yield text
                continue

            # Handle fully completed output items
            if isinstance(data, ResponseOutputItemDoneEvent):
                item = getattr(data, "item", None)
                if item and getattr(item, "type", None) == "message":
                    for p in getattr(item, "content", []) or []:
                        if getattr(p, "type", None) in ("output_text", "text"):
                            text = getattr(p, "text", None)
                            if text:
                                yield text

    except MaxTurnsExceeded:
        yield "\n\n⚠️ The agent exceeded the maximum number of turns. Please try a more specific topic."
    except Exception as exc:
        error_str = str(exc)
        if "503" in error_str or "Service Unavailable" in error_str:
            yield "\n\n⚠️ Search API temporarily unavailable. Please try again in a moment."
        else:
            yield f"\n\n❌ Error: {type(exc).__name__}: {exc}"


@app.post("/search")
async def search_news(request: SearchRequest):
    """
    Search for news on a topic and stream the newsletter generation.
    Uses the multi-agent VM workflow.
    """
    async def generate():
        async for chunk in stream_vm_workflow(request.query):
            yield chunk
    
    return StreamingResponse(
        generate(),
        media_type="text/plain; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Transfer-Encoding": "chunked",
        }
    )


@app.post("/newsletter")
async def generate_newsletter_endpoint(request: NewsletterRequest):
    """
    Generate a newsletter for a topic/category.
    Uses the multi-agent VM workflow.
    """
    topic = request.topic if request.topic else request.category
    if request.category and request.category != "all" and not request.topic:
        topic = f"{request.category} news"
    
    async def generate():
        async for chunk in stream_vm_workflow("Generate a newsletter for the topic:" + topic):
            yield chunk
    
    return StreamingResponse(
        generate(),
        media_type="text/plain; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Transfer-Encoding": "chunked",
        }
    )


@app.get("/health")
async def health_check():
    """Health check endpoint for the API."""
    return {"status": "ok", "service": "NewsAggregator API"}


@app.post("/completions")
def completions(request: Request):

    return 1

async def composite_workflow(input_text: str) -> dict:
    global openai_client, http_client
    if openai_client is None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set")
        openai_client = AsyncOpenAI(api_key=api_key)
        try:
            set_default_openai_client(openai_client)
        except Exception:
            pass
    if http_client is None:
        http_client = httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0))
    from NA_agents.web_search_agent import web_search_agent
    from NA_agents.composite_agent import build_composite_agent
    composite_agent = build_composite_agent(
        tools=[
            web_search_agent.as_tool(
                tool_name="web_search_agent",
                tool_description="Searches the web for recent and relevant public news stories about the requested topic.",
            )
        ],
    )
    try:
        result = Runner.run_streamed(starting_agent=composite_agent, input=input_text, max_turns=20)
        async for event in result.stream_events():
            if event.type == "raw_response_event" and isinstance(event.data, ResponseTextDeltaEvent):
                print(event.data.delta, end="", flush=True)
    except MaxTurnsExceeded as mte:
        print("MaxTurnsExceeded: the runner exceeded the allowed number of turns.")
        print("This usually means agents kept returning control to each other or did not produce a terminal output.")
        print("Consider inspecting the raw turn outputs or reducing available return handoffs.")
        raise
    except Exception as exc:
        # Surface detailed error for debugging (e.g., tool_choice vs tools mismatch)
        print("Error streaming response:", type(exc).__name__, getattr(exc, "args", exc))
        raise

    return result

async def run_workflow(input_text: str) -> dict:
    """Run the agent workflow starting with the orchestrator and return the result."""
    # Ensure clients are initialized if running as a standalone script
    # (FastAPI startup event won't fire in this mode)
    global openai_client, http_client
    if openai_client is None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set")
        openai_client = AsyncOpenAI(api_key=api_key)
        try:
            set_default_openai_client(openai_client)
        except Exception:
            pass
    if http_client is None:
        http_client = httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0))
    from NA_agents.news_agent import build_news_agent
    from NA_agents.newsletter_agent import build_newsletter_agent
    from NA_agents.orchestrator import build_orchestrator_agent
    from NA_agents.web_search_agent import web_search_agent

    newsletter_agent = build_newsletter_agent()

    news_agent = build_news_agent(
        tools=[
            web_search_agent.as_tool(
                tool_name="web_search_agent",
                tool_description="Searches the web for recent and relevant public news stories about the requested topic.",
            )
        ],
        handoffs=[
            handoff(
                newsletter_agent,
                tool_name_override="newsletter_generation_agent",
                tool_description_override="Generates a formatted newsletter based on gathered news stories and user preferences",
            )
        ],
    )

    orchestrator_handoff_prompt = (
        """
        General return to orchestrator handoff for multi step workflows.
        Purpose: use this tool to return control to the orchestrator agent after completing your current task.
        """
    )

    orchestrator_agent = build_orchestrator_agent(
        handoffs=[
            handoff(
                news_agent,
                tool_name_override="news_agent",
                tool_description_override="Gathers recent and relevant public news based on user queries.",
            )
        ]
    )

    # Ensure agents are allowed to call tools automatically (avoid 'required' without tools)
    try:
        if getattr(orchestrator_agent, "model_settings", None) is not None:
            setattr(orchestrator_agent.model_settings, "tool_choice", "auto")
        if getattr(news_agent, "model_settings", None) is not None:
            setattr(news_agent.model_settings, "tool_choice", "auto")
    except Exception:
        pass

    # news_agent.handoffs.append(
    #     handoff(
    #         orchestrator_agent,
    #         tool_name_override="orchestrator_agent_handoff",
    #         tool_description_override=orchestrator_handoff_prompt,
    #     )
    # )

    # Debug: show wiring so we can confirm tools/handoffs exist
    try:
        print("orchestrator.handoffs:", [getattr(h, 'tool_name', str(h)) for h in getattr(orchestrator_agent, 'handoffs', [])])
        print("news_agent.tools:", [getattr(t, 'tool_name', getattr(t, 'name', str(t))) for t in getattr(news_agent, 'tools', [])])
    except Exception:
        pass

    # Execute the workflow and stream events. Use a slightly higher max_turns
    # for debugging; also catch MaxTurnsExceeded to provide a clearer message.
    from agents.exceptions import MaxTurnsExceeded

    # run_cfg = RunConfig()

    try:
        result = Runner.run_streamed(starting_agent=orchestrator_agent, input=input_text, max_turns=20)
        async for event in result.stream_events():
            if event.type == "raw_response_event" and isinstance(event.data, ResponseTextDeltaEvent):
                print(event.data.delta, end="", flush=True)
    except MaxTurnsExceeded as mte:
        print("MaxTurnsExceeded: the runner exceeded the allowed number of turns.")
        print("This usually means agents kept returning control to each other or did not produce a terminal output.")
        print("Consider inspecting the raw turn outputs or reducing available return handoffs.")
        raise
    except Exception as exc:
        # Surface detailed error for debugging (e.g., tool_choice vs tools mismatch)
        print("Error streaming response:", type(exc).__name__, getattr(exc, "args", exc))
        raise

    return result

    

async def run_VM_workflow(input_text: str) -> dict:
    """Run the orchestrator-led workflow with augmented streaming output.

    Augmentation includes:
    - 'Switched to XXX Agent' messages when the active agent changes.
    - Natural-language summaries of tool calls (e.g., 'Searching the web for nvidia recent developments').
    """
    client_setup()
    import json
    from datetime import datetime
    from openai.types.responses import (
        ResponseFunctionToolCall,
        ResponseContentPartDoneEvent,
    )

    # Inject today's date into the input to ensure agents use current date
    today = datetime.now().astimezone().strftime("%B %d, %Y")
    enriched_input = f"{input_text}\n\n[System Note: Today's date is {today}. Use this date for all temporal queries and ensure articles are from recent days/weeks unless otherwise specified.]"

    # Track current agent to detect switches
    current_agent_name: str | None = None
    last_tool_call: str | None = None  # Track last tool call to avoid duplicates

    def describe_tool_call(tool_name: str, arguments: str) -> str:
        """Return a natural-language description of a tool call."""
        try:
            args = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError:
            args = {}

        # web_search_agent: expects 'input' key with search query
        if tool_name == "web_search_agent":
            query = args.get("input") or args.get("query") or ""
            if query:
                # Clean up the query for display
                query_display = query.replace(" as of ", "").replace("December 22, 2025", "").strip()
                return f"🔎 Searching for: {query_display}"
            return "🔎 Searching the web..."
        # grouping_agent or grouping_agent_tool
        if "grouping" in tool_name.lower():
            return "📂 Organizing stories into sections and removing duplicates..."
        # newsletter_generation_agent / newsletter_agent
        if "newsletter" in tool_name.lower():
            return "📰 Generating formatted newsletter..."
        # planner_agent
        if "planner" in tool_name.lower():
            return "📝 Creating a structured plan..."
        # orchestrator handoff
        if "orchestrator" in tool_name.lower():
            return "↩️ Returning control to orchestrator..."
        # news_agent handoff
        if "news" in tool_name.lower():
            return "📰 Handing off to news agent..."
        # Fallback
        return f"🛠️ Calling tool: {tool_name}"

    planner_agent = build_planner_agent()
    newsletter_agent = build_newsletter_agent()
    grouping_agent = build_grouping_agent()
    news_agent = build_news_agent(
        tools=[
            web_search_agent.as_tool(
                tool_name="web_search_agent",
                tool_description="Use this agent to search for recent and relevant public news stories about the requested topic. It returns a list of stories " \
                "with headline, published date, source, and canonical link and 3-5 key points comprehensively summarizing the story.",
            ),
        #     grouping_agent.as_tool(
        #         tool_name="grouping_agent_tool",
        #         tool_description=dedent("""
        #         Purpose: Post-search consolidation for newsletter workflows.
        #         What this tool does:
        #         Organizes gathered web search items into logical subsections by topic/aspect.
        #         - Merges duplicates or near-duplicates into a single representative story.
        #         - Preserves original fields (headline, date, source, link, key points) without altering content.
        #         When to use:
        #         - Always after web_search_agent completes, before handing off to newsletter_generation_agent."""),
        #     )
        ],
        handoffs=[
            handoff(
                newsletter_agent,
                tool_name_override="newsletter_generation_agent",
                tool_description_override="Use this agent to generate a comprehensive newsletter based on the search results. This agent will handle the final newsletter generation after the search agent has completed its search and analysis.",
            )
        ],
    )


    orchestrator_agent = build_orchestrator_agent(
        tools=
        [planner_agent.as_tool(
        tool_name="planner_agent",
        tool_description=dedent("""Use this agent to create a structured plan or outline based on the user's request. 
        This agent helps in breaking down complex tasks into manageable" steps and provides a clear roadmap
        for execution. It is particularly useful for organizing information and ensuring all aspects of the user's request are addressed. 
        The input" to this agent must include the full, verbatim user query, the complete conversation context/history to date (including system,
        user, assistant, and tool messages), and the full list of tools and handoffs available to you in complete schema form."

            """)),],
        handoffs=[
            handoff(
                news_agent,
                tool_name_override="news_agent",
                tool_description_override=dedent("""
                Purpose: Gather recent and relevant public news on the user's requested topic.
                What this agent does:
                - Uses the web_search_agent tool to search reputable public sources.
                - Returns a structured list of articles including: headline, published date (yyyy-mm-dd), source, brief verbatim excerpt/summary, and canonical link.
                - After gathering, it may hand off to the newsletter_generation_agent to format the results into a newsletter when appropriate.
                When to hand off here:
                - The user asks to research or find recent news on a topic.
                - The plan indicates an external public web news search step is required before synthesis.
                Invocation:
                - Pass the user's topic verbatim and any relevant context from the plan.
                """
                )),
                handoff(
                newsletter_agent,
                tool_name_override="newsletter_agent",
                tool_description_override="""Use ONLY to synthesize a newsletter from EXISTING gathered articles in the chat history. 
                Does not perform research. Appropriate after Search/Research when the user asks to generate a newsletter from collected news stories or articles.
                """)])
    
        
    orchestrator_handoff = dedent("""
    General return-to-orchestrator handoff for multi-step workflows.
    Purpose:
    Use this tool to return control to the AI@MS Agent Orchestrator when:
    - Your step is complete and further steps are required (per the user's request or your assessment), or
    - Another agent/workflow is better suited for the next action (e.g., external web/news research, post-search grouping/consolidation, newsletter generation, report/PPT creation, additional analytics), or
    You are blocked, missing inputs, out-of-scope, or lack required permissions.
    What the tool does:
    When you call this tool, the runtime/orchestrator will:
    Capture the latest user request and your recent messages.
    Capture relevant tool calls and outputs from this step.
    Use that context to route to the next appropriate agent or workflow.
    - You do **not** need to manually copy raw tool outputs, IDs, or user instructions into the chat when handing off.
    Usage rules:
    -
    Call this tool as the final action of your turn whenever a follow-on step outside your scope is needed.
    - Do **not** execute the next step yourself.
    Do **not** print any handoff payload, tool inputs, or raw outputs in the user-facing chat.
    Do **not** ask the user to confirm that you should hand off; if conditions for handoff are met, just call the tool. You may optionally include a short, user-friendly line such as:
    -
    "Next step: external research will be handled by another workflow."
    but the actual handoff is the tool call, not that line.""")
                                
    # REMOVED: This handoff back to orchestrator causes an infinite loop
    # The news agent should complete its work and hand off to newsletter_agent instead
    # news_agent.handoffs.append(
    #     handoff(
    #     orchestrator_agent,
    #     tool_name_override="orchestrator_agent_handoff",
    #     tool_description_override=orchestrator_handoff)
    # )

    # ─────────────────────────────────────────────────────────────────────────
    # Streaming with augmented output (agent switches + tool-call descriptions)
    # ─────────────────────────────────────────────────────────────────────────
    retry_count = 0
    max_retries = 0
    
    # Configure the runner to handle reasoning items properly during agent handoffs
    
    def drop_reasoning_items(items: list[dict]) -> list[dict]:
    # items are Responses "input items"
        return [it for it in items if it.get("type") != "reasoning"]

    run_config = RunConfig(
        nest_handoff_history=False,          # avoid re-wrapping history into a summary block (optional but helps)
        handoff_history_mapper=drop_reasoning_items,
    )
    def print_done_content(data: Any) -> bool:
        """
        Prints non-delta output that often contains the final newsletter text.
        Returns True if something was printed.
        """
        # 1) Content parts that complete (common for long outputs)
        if isinstance(data, ResponseContentPartDoneEvent):
            part = getattr(data, "part", None)
            if part and getattr(part, "type", None) in ("output_text", "text"):
                text = getattr(part, "text", None)
                if text:
                    print(text, end="", flush=True)
                    return True

        # 2) Entire output item completes (may contain message content)
        if isinstance(data, ResponseOutputItemDoneEvent):
            item = getattr(data, "item", None)
            if item and getattr(item, "type", None) == "message":
                for p in getattr(item, "content", []) or []:
                    if getattr(p, "type", None) in ("output_text", "text"):
                        text = getattr(p, "text", None)
                        if text:
                            print(text, end="", flush=True)
                            return True

        return False
    
    while retry_count <= max_retries:
        try:
            result = Runner.run_streamed(
                starting_agent=orchestrator_agent,
                input=enriched_input,
                max_turns=30,
                run_config=run_config,               # <-- important: pass it
            )
            async for event in result.stream_events():
                # ─── Detect agent switch ───────────────────────────────────────────
                agent_obj = getattr(result, "current_agent", None) or getattr(result, "_current_agent", None)

                if agent_obj is not None:
                    agent_name = agent_obj if isinstance(agent_obj, str) else getattr(agent_obj, "name", None)
                    if agent_name and agent_name != current_agent_name:
                        current_agent_name = agent_name
                        print(f"\n\n🤖 Switched to {current_agent_name}\n", flush=True)

                # ─── Handle raw response events ────────────────────────────────────
                if event.type != "raw_response_event":
                    continue

                data = event.data

                # ─── Tool call descriptions (handoffs / tools) ─────────────────────
                if hasattr(data, "item") and hasattr(data.item, "name"):
                    item = data.item
                    tool_call_id = f"{item.name}_{getattr(item, 'arguments', '')[:50]}"
                    if tool_call_id != last_tool_call:
                        last_tool_call = tool_call_id
                        print(f"\n{describe_tool_call(item.name, getattr(item, 'arguments', ''))}\n", flush=True)

                # ─── Stream incremental text deltas ────────────────────────────────
                if isinstance(data, ResponseTextDeltaEvent):
                    delta_text = data.delta
                    if delta_text and len(delta_text) < 500:
                        print(delta_text, end="", flush=True)
                    continue

                # ─── Handle completed content parts (MOST NEWSLETTER OUTPUT) ───────
                if isinstance(data, ResponseContentPartDoneEvent):
                    part = getattr(data, "part", None)
                    if part and getattr(part, "type", None) in ("output_text", "text"):
                        text = getattr(part, "text", None)
                        if text:
                            print(text, end="", flush=True)
                    continue

                # ─── Handle fully completed output items (fallback) ────────────────
                if isinstance(data, ResponseOutputItemDoneEvent):
                    item = getattr(data, "item", None)
                    if item and getattr(item, "type", None) == "message":
                        for p in getattr(item, "content", []) or []:
                            if getattr(p, "type", None) in ("output_text", "text"):
                                text = getattr(p, "text", None)
                                if text:
                                    print(text, end="", flush=True)
            
            # If we successfully completed, break out of retry loop
            break

        except MaxTurnsExceeded:
            print("\n⚠️ MaxTurnsExceeded: the runner exceeded the allowed number of turns.")
            raise
        except Exception as exc:
            error_str = str(exc)
            # Handle 503 errors with retry logic
            if "503" in error_str or "Service Unavailable" in error_str or "temporarily unavailable" in error_str.lower():
                retry_count += 1
                if retry_count <= max_retries:
                    wait_time = 2 ** retry_count  # Exponential backoff: 2, 4, 8 seconds
                    print(f"\n⚠️ Search API temporarily unavailable (503). Retrying in {wait_time}s... (attempt {retry_count}/{max_retries})")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    print(f"\n❌ Search API unavailable after {max_retries} retries. This is likely due to:")
                    print("   • Rate limiting from the search provider (Brave Search API)")
                    print("   • Temporary service outage")
                    print("   • API quota exhausted")
                    print("\n💡 Solutions:")
                    print("   • Wait a few minutes and try again")
                    print("   • Reduce the number of search queries in your agent prompts")
                    print("   • Check your search API key/quota limits")
                    raise
            else:
                print(f"\n❌ Error streaming response: {type(exc).__name__} {exc}")
                raise

    return result


if __name__ == "__main__":
    # Small demo run: orchestrator-led workflow
    # output = asyncio.run(run_workflow("Create a newsletter about the latest advancements in AI."))
    # output = asyncio.run(composite_workflow("Create a newsletter about the latest advancements in AI."))
    output = asyncio.run(run_VM_workflow("Create a newsletter about the latest advancements in AI."))
    print(output)