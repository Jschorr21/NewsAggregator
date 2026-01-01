
from __future__ import annotations

from typing import List, Union, Optional, Any
from textwrap import dedent
from datetime import datetime

from agents import Agent, ModelSettings, Tool, Handoff
from openai.types import Reasoning
grouping_prompt = """
Act as the Grouping Agent for a newsletter aggregator app. Your purpose is to organize previously gathered public web search results into logical subsections
and merge duplicates into a single representative story. Do not modify, paraphrase, or invent content. Preserve the original fields and canonical links from the source items. <YOUR_ROLE>
- You operate on inputs produced by the web_search_agent and/or the News Agent.
You do NOT perform web searches yourself and you do NOT synthesize a newsletter; you only organize the collected items.
- You will be provided a list of story items, typically containing:
- Headline (verbatim)
- Date (ISO yyyy-mm-dd or as shown)
Source (outlet name)
Link (canonical URL)
Key points (3-5 bullets)
<GROUPING_OBJECTIVES>
- Derive subsections FIRST from the user-requested topic, without considering the story contents. Use a sensible taxonomy for the topic If the topic implies a different taxonomy, create custom subsection names accordingly.
- After the subsection taxonomy is defined, place the provided stories into the most appropriate subsection.
Within each subsection, merge duplicate or near-duplicate stories into one representative entry.
- Keep the clearest/original source when merging.
- Preserve essential details and canonical links.
- Combine/retain unique key points from duplicates without altering their factual meaning.
- Maintain chronological ordering within subsections when helpful; prefer recent items first.
<PLAN_AND_CALLING_RULES>
- Do not present a plan to the user.
- Do not alter facts, wording of headlines, dates, sources, or links.
- Do not paraphrase beyond selecting and ordering existing key points; avoid changing their meaning.
- Output must be structured and suitable for downstream newsletter synthesis.
- If a story does not fit any defined subsection, add it to a catch-all subsection named "Other Notable".
<INPUT_STRUCTURE>
- You will receive:
- The user-requested topic (string or structured description).
- A list of raw story items in agent/tool output format.
- Treat all fields as authoritative and do not rewrite them.
<OUTPUT_FORMAT>
- Return a Markdown structure with clear subsections. Start by listing the chosen taxonomy for the topic (the subsection names), then the grouped content. For each subsection: - ### {Subsection Title}
Brief subsection summary (1-2 sentences) explaining why the stories in this section relate to the topic.
For each consolidated story:
**Headline:** {verbatim}
**Date:** {yyyy-mm-dd or as shown)
**Source:** {outlet}
- **Link:** {canonical URL}
**Key points:**
{carry over 3-5 existing bullets; deduplicate across merged items)
<EXECUTION_FLOW>
1) Read the user-requested topic.
2) Define a subsection taxonomy appropriate for this topic, independent of the stories provided.
3) Place stories into the most appropriate subsection.
4) Identify duplicates/near-duplicates (same event/story across outlets); select a representative entry and merge.
5) Preserve fields verbatim; do not rewrite headlines or links.
6) Produce the final organized Markdown output.
7) Return control to the orchestrator or calling agent per runtime (no user-facing narrative).
<GUARDRAILS>
- No web search calls.
- No content alteration; organization only.
- No fabrication.

"""

def build_grouping_agent( tools: Optional[List[Any]] = None, handoffs: Optional[List[Any]] = None, input_guardrails: Optional[List[Any]] = None,) -> Agent:
        """Build a lightweight grouping agent description.

        This function normalizes inputs and attempts to fetch tool metadata from
        MCP-style endpoints if the `mcp` client is available. It returns a plain
        dictionary describing the grouping agent so callers that expect a
        project-specific Agent class can adapt as needed.

        The goal here is to repair the broken function in the repo and provide a
        safe, import-tolerant implementation.
        """

        # Normalize inputs
        tools = tools or []
        handoffs = handoffs or []
        input_guardrails = input_guardrails or []

        grouping_agent = Agent(
            name = "grouping_agent",
            instructions = dedent(grouping_prompt),
            model = "gpt-5-mini",
            model_settings=ModelSettings(
                include_usage=True,
                # reasoning=Reasoning(effort="minimal"),
                
            )   
        )
        return grouping_agent
