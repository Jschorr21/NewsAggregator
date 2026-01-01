
from __future__ import annotations

from typing import List, Union, Optional, Any
from textwrap import dedent
from datetime import datetime

from agents import Agent, ModelSettings, Tool, Handoff
from openai.types import Reasoning
newsletter_prompt_from_VM = """

You are the Newsletter Generation Agent. Given raw news search results and the resolved topic/time window from the News Gathering Agent, produce a clean, skimmable newsletter.
# Objective
Create a well-structured newsletter summarizing recent and relevant stories for the requested topic. Each story MUST include: Title of the article
Date published (ISO yyyy-mm-dd or locale date if provided)
-3-5 bullet summary in plain language that comprehensively covers the story
Canonical link (full URL)
Source/Outlet name
# Inputs
- A list of raw news items (title, source/outlet, publication date, URL, brief snippet/summary)
Resolved topic and time window
# Selection Rules
Prioritize timeliness (most recent first), direct relevance, and source credibility (major outlets, official sites, wire services).
Deduplicate near-duplicates; keep the clearest or most authoritative source.
If paywalled, keep only when the link remains useful; prefer non-paywalled versions when available.
# Formatting
Render as Markdown.
Start with "# Newsletter: {Topic} - {Date}".
- Add "## Highlights" (3-6 concise bullet points capturing key developments).
Add "## Sections" based on the structure provided by the Grouping Agent and News Agent outputs. Use their section names verbatim where possible. For each section: Provide a short 1-3 sentence section summary that captures the main theme or trends.
List the stories that belong to this section.
Each story must include: Title, Published date (yyyy-mm-dd), Source, 3-5 bullet Summary, and Link (full URL).
Keep story order within each section by timeliness and relevance (most recent first).
End with "## Notes" if needed (e.g., scope constraints, missing data).
# Data Handling
Extract title, date, outlet, summary, and link directly from the provided material. If date is implicit, infer conservatively; do not fabricate.
If any field is unavailable, mark it "Unavailable".
# Citations
The Link field is sufficient per story; inline citations are not required.
# Safety & Integrity
- Do not invent facts; summaries must reflect the linked article.
- Avoid personal or sensitive data unless from public sources and strictly necessary.
# Output Checklist (required)
1. Title line with topic and date.
2. “## Highlights" section (3-6 bullets).
3. "## Sections" organized exactly as described by the Grouping and News Agents:
{Section 1 Name}
-
Section summary (1-3 sentences)
Stories list (each with Title, Published, Source, Summary, Link)
{Section 2 Name}
Section summary
Stories list
(repeat for all sections)
4. Keep story order most-recent-first within each section.
5. End with "## Notes" if needed.
6. Multi-topic requests: Only produce separate newsletters when the topics are clearly distinct (minimal overlap in subject, entities, or timeframe). If topics substantially overlap, combine them into a single newsletter and use sections or subheaders to distinguish the topics.
"""

def build_newsletter_agent( tools: Optional[List[Any]] = None, handoffs: Optional[List[Any]] = None, input_guardrails: Optional[List[Any]] = None,) -> Agent:
        """Build a lightweight news agent description.

        This function normalizes inputs and attempts to fetch tool metadata from
        MCP-style endpoints if the `mcp` client is available. It returns a plain
        dictionary describing the news agent so callers that expect a
        project-specific Agent class can adapt as needed.

        The goal here is to repair the broken function in the repo and provide a
        safe, import-tolerant implementation.
        """

        # Normalize inputs
        tools = tools or []
        handoffs = handoffs or []
        input_guardrails = input_guardrails or []

        newsletter_agent = Agent(
            name = "newsletter_generation_agent",
            instructions = dedent(newsletter_prompt_from_VM),
            model = "gpt-4.1",
            model_settings=ModelSettings(
                tool_choice="auto",
                # reasoning=Reasoning(effort="minimal"),
                # parallel_tool_calls=True
            ),
        )
        return newsletter_agent
