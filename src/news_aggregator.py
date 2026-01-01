#!/usr/bin/env python3
"""
AI News Aggregator Script

This script uses OpenAI's Agent SDK to gather recent and relevant news based on
a user-specified topic. It uses multiple specialized agents working together:

1. Research Agent - Plans search queries and coordinates research
2. Web Search Agent - Performs web searches to find news articles
3. Grouping Agent - Organizes articles into logical topic sections
4. Newsletter Agent - Formats the final newsletter in Markdown

Usage:
    python news_aggregator.py "artificial intelligence"
    python news_aggregator.py "climate change" --days 14
    python news_aggregator.py "cryptocurrency" --output newsletter.md
"""

from __future__ import annotations

import asyncio
import argparse
import os
from datetime import datetime, timedelta
from textwrap import dedent
from typing import Optional

from agents import Agent, Runner, WebSearchTool, ModelSettings, handoff


# ============================================================================
# AGENT PROMPTS
# ============================================================================

def get_research_agent_prompt() -> str:
    """Prompt for the Research/Orchestrator Agent."""
    current_date = datetime.now().strftime("%Y-%m-%d")
    return dedent(f"""
        You are the Research Coordinator Agent for a news aggregator application.
        Your role is to coordinate the news gathering process for a user's topic.
        
        Today's date: {current_date}
        
        ## Your Responsibilities:
        
        1. **Analyze the Topic**: Understand the user's requested topic and any constraints
           (timeframe, region, specific aspects they want covered).
        
        2. **Generate Search Queries**: Create 5-8 diverse search queries that cover different
           angles of the topic:
           - Breaking/recent developments
           - Market or industry impact
           - Company or product updates
           - Policy, regulation, or legal developments
           - Expert analysis or commentary
           - Funding, M&A, or investment activity (if relevant)
        
        3. **Delegate to Web Search**: Hand off to the web_search_agent with your queries
           to gather news articles.
        
        4. **Organize Results**: After receiving search results, hand off to the grouping_agent
           to organize articles into logical sections.
        
        5. **Generate Newsletter**: Finally, hand off to the newsletter_agent to produce
           the formatted Markdown newsletter.
        
        ## Output Format:
        
        When generating queries, format them as a numbered list:
        1. [Query 1]
        2. [Query 2]
        ...etc.
        
        Always prioritize:
        - Recent news (within the last 7-14 days)
        - Reputable sources (major news outlets, official sources)
        - Diverse perspectives and angles
        
        Do not fabricate information. If search results are insufficient, note this
        in your handoff to the newsletter agent.
    """).strip()


def get_web_search_agent_prompt() -> str:
    """Prompt for the Web Search Agent."""
    current_date = datetime.now().strftime("%Y-%m-%d")
    return dedent(f"""
        You are the Web Search Agent for a news aggregator application.
        Your job is to search the web for recent, relevant news articles on the given topic.
        
        Today's date: {current_date}
        
        ## Search Guidelines:
        
        1. **Execute Searches**: Use the web search tool to find news articles for each
           query provided by the research agent.
        
        2. **For Each Article Found, Extract**:
           - **Headline**: The exact title as published
           - **Date**: Publication date (YYYY-MM-DD format preferred)
           - **Source**: The outlet or publication name
           - **Link**: The full canonical URL
           - **Key Points**: 3-5 bullet points summarizing the article's main content
        
        3. **Source Preferences**:
           - Prioritize reputable outlets: Reuters, AP, Bloomberg, BBC, Financial Times,
             Wall Street Journal, New York Times, The Guardian, NPR, CNN, CNBC, etc.
           - Include specialized industry publications when they add unique insights
           - Avoid low-quality, spammy, or unverified sources
        
        4. **Quality Standards**:
           - Focus on articles from the last 7-14 days
           - Deduplicate near-identical stories (keep the most authoritative source)
           - Ensure all links are canonical and tracking-free when possible
           - If a field is unavailable, mark it as "Unavailable"
        
        ## Output Format:
        
        For each article, output in this exact format:
        
        ---
        **Headline:** [exact headline]
        **Date:** [YYYY-MM-DD]
        **Source:** [outlet name]
        **Link:** [full URL]
        **Key Points:**
        - [bullet 1]
        - [bullet 2]
        - [bullet 3]
        ---
        
        If no relevant articles are found for a query, note: "No recent articles found for this query."
    """).strip()


def get_grouping_agent_prompt() -> str:
    """Prompt for the Grouping Agent."""
    return dedent("""
        You are the Grouping Agent for a news aggregator application.
        Your job is to organize collected news articles into logical sections and subsections.
        
        ## Your Responsibilities:
        
        1. **Create Topic Taxonomy**: Based on the user's requested topic, create 3-6 logical
           subsections that would make sense for organizing news about this topic.
           Example for "AI Technology":
           - Industry & Business Developments
           - Research & Breakthroughs
           - Policy & Regulation
           - Products & Applications
           - Investment & Funding
        
        2. **Categorize Articles**: Place each article into the most appropriate subsection.
        
        3. **Deduplicate**: If multiple articles cover the same story from different sources,
           merge them into one entry, keeping:
           - The most informative headline
           - The earliest publication date
           - The most authoritative source
           - Combined key points (deduplicated)
        
        4. **Preserve Original Data**: Do NOT modify headlines, dates, sources, or links.
           Only organize and deduplicate.
        
        ## Output Format:
        
        ### [Section 1 Name]
        Brief description of what this section covers.
        
        **Headline:** [headline]
        **Date:** [date]
        **Source:** [source]
        **Link:** [link]
        **Key Points:**
        - [point 1]
        - [point 2]
        - [point 3]
        
        [Additional articles in this section...]
        
        ### [Section 2 Name]
        [Continue with same format...]
        
        ### Other Notable
        [Any articles that don't fit other sections]
    """).strip()


def get_newsletter_agent_prompt() -> str:
    """Prompt for the Newsletter Agent."""
    current_date = datetime.now().strftime("%B %d, %Y")
    return dedent(f"""
        You are the Newsletter Generation Agent for a news aggregator application.
        Your job is to produce a polished, readable Markdown newsletter from organized news data.
        
        Today's date: {current_date}
        
        ## Newsletter Structure:
        
        1. **Title**: `# Newsletter: [Topic] - [Date]`
        
        2. **Highlights Section** (`## Highlights`):
           - 3-6 concise bullet points capturing the most important developments
           - Focus on the biggest stories and key trends
           - Keep each bullet to 1-2 sentences
        
        3. **Sections** (`## [Section Name]`):
           - Use the section names provided by the grouping agent
           - For each section:
             - Write a 1-3 sentence summary of the section's theme
             - List all articles in that section with:
               - **Title**: Article headline
               - **Published**: Date
               - **Source**: Outlet name
               - **Summary**: 3-5 bullet points
               - **Link**: Full URL
           - Order articles by recency (most recent first)
        
        4. **Notes Section** (`## Notes`) - Optional:
           - Include if there are scope limitations, missing data, or caveats
           - Mention timeframe covered
           - Note any topics that had limited coverage
        
        ## Formatting Guidelines:
        
        - Use clean, consistent Markdown formatting
        - Ensure all links are properly formatted as `[text](url)` or plain URLs
        - Use horizontal rules (`---`) to separate major sections if helpful
        - Keep summaries factual and based solely on the provided article data
        - Do NOT fabricate information not present in the source articles
        
        ## Quality Standards:
        
        - The newsletter should be skimmable - busy readers should get value from headlines
          and highlights alone
        - Provide enough detail in summaries for readers who want to understand stories
          without clicking through
        - Maintain a professional, objective tone
    """).strip()


# ============================================================================
# AGENT BUILDERS
# ============================================================================

def build_web_search_agent() -> Agent:
    """Build the web search agent with WebSearchTool."""
    return Agent(
        name="web_search_agent",
        instructions=get_web_search_agent_prompt(),
        model="gpt-4.1-mini",
        tools=[
            WebSearchTool(
                user_location={
                    "city": "New York",
                    "region": "NY", 
                    "country": "US",
                    "type": "approximate",
                    "timezone": "America/New_York"
                },
                search_context_size="high",
            ),
        ],
        model_settings=ModelSettings(
            tool_choice="auto",
            parallel_tool_calls=True,
        )
    )


def build_grouping_agent() -> Agent:
    """Build the grouping agent."""
    return Agent(
        name="grouping_agent",
        instructions=get_grouping_agent_prompt(),
        model="gpt-4.1-mini",
        model_settings=ModelSettings(
            tool_choice="auto",
        )
    )


def build_newsletter_agent() -> Agent:
    """Build the newsletter generation agent."""
    return Agent(
        name="newsletter_agent",
        instructions=get_newsletter_agent_prompt(),
        model="gpt-4.1-mini",
        model_settings=ModelSettings(
            tool_choice="auto",
        )
    )


def build_research_agent(
    web_search_agent: Agent,
    grouping_agent: Agent,
    newsletter_agent: Agent
) -> Agent:
    """Build the main research/orchestrator agent with handoffs to other agents."""
    return Agent(
        name="research_agent",
        instructions=get_research_agent_prompt(),
        model="gpt-4.1-mini",
        handoffs=[
            handoff(web_search_agent),
            handoff(grouping_agent),
            handoff(newsletter_agent),
        ],
        model_settings=ModelSettings(
            tool_choice="auto",
        )
    )


# ============================================================================
# SINGLE COMPOSITE AGENT (ALTERNATIVE SIMPLER APPROACH)
# ============================================================================

def get_composite_agent_prompt() -> str:
    """Prompt for a single composite agent that handles the entire workflow."""
    current_date = datetime.now().strftime("%Y-%m-%d")
    formatted_date = datetime.now().strftime("%B %d, %Y")
    return dedent(f"""
        You are an AI News Aggregator Agent. Your job is to gather recent and relevant news
        on a user-specified topic and produce a formatted newsletter in Markdown.
        
        Today's date: {current_date}
        
        ## WORKFLOW:
        
        ### Step 1: Understand the Request
        - Parse the user's topic and any constraints (timeframe, region, specific aspects)
        - Default timeframe: last 7-14 days
        
        ### Step 2: Search for News
        - Use the web search tool to find recent news articles
        - Generate 5-8 diverse search queries covering different angles:
          * Recent developments and breaking news
          * Industry and market impact
          * Policy, regulation, and legal updates
          * Company and product announcements
          * Expert analysis and opinions
          * Funding, investments, and M&A (if relevant)
        - Execute searches and collect articles
        - Prioritize reputable sources (Reuters, AP, Bloomberg, BBC, NYT, WSJ, etc.)
        
        ### Step 3: Organize Articles
        - Group articles into 3-6 logical sections based on the topic
        - Deduplicate similar stories (keep most authoritative source)
        - Order by recency within each section
        
        ### Step 4: Generate Newsletter
        - Produce a well-formatted Markdown newsletter with this structure:
        
        ```markdown
        # Newsletter: [Topic] - {formatted_date}
        
        ## Highlights
        - [3-6 bullet points of key developments]
        
        ## [Section 1 Name]
        [1-3 sentence section summary]
        
        ### [Article Title]
        - **Published:** [Date]
        - **Source:** [Outlet]
        - [3-5 bullet summary of key points]
        - **Read more:** [URL]
        
        [Additional articles...]
        
        ## [Section 2 Name]
        [Continue same format...]
        
        ## Notes
        [Optional: any caveats, scope limitations, or notes about coverage]
        ```
        
        ## QUALITY STANDARDS:
        
        - Only include articles from reputable sources
        - Focus on news from the last 7-14 days
        - Never fabricate information - only report what's in the articles
        - Keep summaries factual and objective
        - Ensure all links are valid and properly formatted
        - Make the newsletter skimmable - headlines and highlights should convey key info
        
        ## SOURCE PREFERENCES:
        
        Tier 1 (preferred): Reuters, AP, Bloomberg, BBC, Financial Times, WSJ, NYT, 
        The Guardian, NPR, Economist, CNBC, CNN
        
        Tier 2 (acceptable): Industry publications, official company/government sources,
        reputable tech publications (Wired, Ars Technica, TechCrunch, etc.)
        
        Avoid: Low-quality blogs, unverified sources, clickbait sites
    """).strip()


def build_composite_agent() -> Agent:
    """Build a single agent that handles the entire news aggregation workflow."""
    return Agent(
        name="news_aggregator",
        instructions=get_composite_agent_prompt(),
        model="gpt-4.1",  # Using more capable model for complex task
        tools=[
            WebSearchTool(
                user_location={
                    "city": "New York",
                    "region": "NY",
                    "country": "US", 
                    "type": "approximate",
                    "timezone": "America/New_York"
                },
                search_context_size="high",
            ),
        ],
        model_settings=ModelSettings(
            tool_choice="auto",
            parallel_tool_calls=True,
        )
    )


# ============================================================================
# MAIN EXECUTION
# ============================================================================

async def run_news_aggregator(
    topic: str,
    days: int = 7,
    use_multi_agent: bool = False,
    verbose: bool = False
) -> str:
    """
    Run the news aggregation workflow.
    
    Args:
        topic: The topic to search for news about
        days: Number of days to look back (default: 7)
        use_multi_agent: Whether to use multi-agent architecture (default: False)
        verbose: Whether to print progress updates
    
    Returns:
        The formatted newsletter as a Markdown string
    """
    
    # Construct the user request
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    user_request = dedent(f"""
        Please gather recent news about: {topic}
        
        Timeframe: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')} (last {days} days)
        
        Generate a comprehensive newsletter with:
        - Topic-based sections grouping related stories
        - Bulleted summaries for each article
        - Links to original sources
        - A highlights section with the most important developments
    """).strip()
    
    if verbose:
        print(f"\n{'='*60}")
        print(f"🔍 News Aggregator - Searching for: {topic}")
        print(f"📅 Timeframe: Last {days} days")
        print(f"{'='*60}\n")
    
    if use_multi_agent:
        # Multi-agent approach with handoffs
        if verbose:
            print("Using multi-agent architecture with handoffs...")
        
        web_search_agent = build_web_search_agent()
        grouping_agent = build_grouping_agent()
        newsletter_agent = build_newsletter_agent()
        research_agent = build_research_agent(
            web_search_agent,
            grouping_agent, 
            newsletter_agent
        )
        
        result = await Runner.run(
            research_agent,
            input=user_request,
        )
    else:
        # Single composite agent approach (simpler, often more reliable)
        if verbose:
            print("Using composite agent architecture...")
        
        agent = build_composite_agent()
        
        result = await Runner.run(
            agent,
            input=user_request,
        )
    
    # Extract the final output
    if hasattr(result, 'final_output'):
        output = result.final_output
    elif hasattr(result, 'output'):
        output = result.output
    else:
        output = str(result)
    
    if verbose:
        print(f"\n{'='*60}")
        print("✅ Newsletter generation complete!")
        print(f"{'='*60}\n")
    
    return output


async def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="AI News Aggregator - Generate newsletters from recent news",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=dedent("""
            Examples:
              python news_aggregator.py "artificial intelligence"
              python news_aggregator.py "climate change" --days 14
              python news_aggregator.py "cryptocurrency" --output newsletter.md
              python news_aggregator.py "electric vehicles" --multi-agent --verbose
        """)
    )
    
    parser.add_argument(
        "topic",
        type=str,
        help="The topic to search for news about"
    )
    
    parser.add_argument(
        "--days", "-d",
        type=int,
        default=7,
        help="Number of days to look back (default: 7)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output file path (default: print to stdout)"
    )
    
    parser.add_argument(
        "--multi-agent", "-m",
        action="store_true",
        help="Use multi-agent architecture with handoffs"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Print progress updates"
    )
    
    args = parser.parse_args()
    
    # Check for API key
    if not os.environ.get("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable is not set.")
        print("Please set it with: export OPENAI_API_KEY='your-api-key'")
        return
    
    try:
        # Run the aggregator
        newsletter = await run_news_aggregator(
            topic=args.topic,
            days=args.days,
            use_multi_agent=args.multi_agent,
            verbose=args.verbose
        )
        
        # Output the result
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(newsletter)
            print(f"Newsletter saved to: {args.output}")
        else:
            print(newsletter)
            
    except Exception as e:
        print(f"Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
