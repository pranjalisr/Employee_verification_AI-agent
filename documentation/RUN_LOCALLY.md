#!/usr/bin/env python3
"""
Advanced Employee Work History Research Agent
With real API integrations for web search, LinkedIn, and background checks
"""

import os
import json
import sys
from datetime import datetime
from typing import Optional, Any
import logging
from dotenv import load_dotenv
from anthropic import Anthropic

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Anthropic client
client = Anthropic()

# Optional: Initialize search client based on env vars
SEARCH_PROVIDER = None
try:
    if os.getenv("SERPAPI_KEY"):
        from serpapi import GoogleSearch
        SEARCH_PROVIDER = "serpapi"
        logger.info("Using SerpAPI for web search")
    elif os.getenv("GOOGLE_CUSTOM_SEARCH_KEY"):
        # Placeholder for Google Custom Search
        SEARCH_PROVIDER = "google_custom_search"
        logger.info("Using Google Custom Search")
except ImportError:
    logger.warning("Search API libraries not installed. Using mock search.")
    SEARCH_PROVIDER = None


# Enhanced tools with real API support
TOOLS = [
    {
        "name": "web_search",
        "description": "Search the web for employment history, company records, and professional background using real search APIs",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query (e.g., 'John Doe employment history', 'Jane Smith worked at Apple')"
                },
                "filter_type": {
                    "type": "string",
                    "enum": ["news", "company", "profile", "general"],
                    "description": "Type of search to prioritize"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "linkedin_research",
        "description": "Research LinkedIn profile and professional history",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Full name of the person"
                },
                "location": {
                    "type": "string",
                    "description": "Location/city (optional)"
                },
                "industry": {
                    "type": "string",
                    "description": "Industry or job title (optional)"
                }
            },
            "required": ["name"]
        }
    },
    {
        "name": "company_research",
        "description": "Research company details and verify employment records",
        "input_schema": {
            "type": "object",
            "properties": {
                "company_name": {
                    "type": "string",
                    "description": "Name of the company"
                },
                "person_name": {
                    "type": "string",
                    "description": "Name of employee (for verification)"
                },
                "employment_period": {
                    "type": "string",
                    "description": "Employment dates (e.g., '2020-2023')"
                }
            },
            "required": ["company_name"]
        }
    },
    {
        "name": "background_check_summary",
        "description": "Summarize public background information and identify any red flags",
        "input_schema": {
            "type": "object",
            "properties": {
                "person_name": {
                    "type": "string",
                    "description": "Full name of the person"
                },
                "data_collected": {
                    "type": "object",
                    "description": "All data collected so far"
                }
            },
            "required": ["person_name", "data_collected"]
        }
    },
    {
        "name": "generate_report",
        "description": "Generate final verification report with all findings",
        "input_schema": {
            "type": "object",
            "properties": {
                "person_name": {
                    "type": "string",
                    "description": "Full name of the person"
                },
                "employment_data": {
                    "type": "object",
                    "description": "All verified employment data"
                },
                "sources": {
                    "type": "array",
                    "description": "List of sources used for verification"
                }
            },
            "required": ["person_name", "employment_data"]
        }
    }
]


def serpapi_search(query: str) -> dict:
    """Use SerpAPI for web search"""
    try:
        from serpapi import GoogleSearch
        params = {
            "q": query,
            "api_key": os.getenv("SERPAPI_KEY"),
            "num": 10
        }
        search = GoogleSearch(params)
        results = search.get_dict()
        
        formatted_results = []
        if "organic_results" in results:
            for result in results["organic_results"][:5]:
                formatted_results.append({
                    "title": result.get("title", ""),
                    "link": result.get("link", ""),
                    "snippet": result.get("snippet", "")
                })
        
        return {
            "status": "success",
            "query": query,
            "results": formatted_results,
            "source": "SerpAPI"
        }
    except Exception as e:
        logger.error(f"SerpAPI search failed: {e}")
        return {"status": "error", "error": str(e)}


def mock_search(query: str) -> dict:
    """Fallback mock search"""
    return {
        "status": "success",
        "query": query,
        "results": [
            {
                "title": "Sample Search Result",
                "link": "https://example.com",
                "snippet": f"This is a mock result for: {query}. To use real search, set SERPAPI_KEY environment variable."
            }
        ],
        "source": "mock",
        "note": "Configure real search by setting SERPAPI_KEY in .env file"
    }


def web_search_tool(query: str, filter_type: str = "general") -> dict:
    """Web search with real API fallback"""
    logger.info(f"Searching: {query}")
    
    if SEARCH_PROVIDER == "serpapi":
        return serpapi_search(query)
    else:
        return mock_search(query)


def linkedin_research_tool(name: str, location: Optional[str] = None, industry: Optional[str] = None) -> dict:
    """Research LinkedIn profile"""
    logger.info(f"Researching LinkedIn profile for: {name}")
    
    search_query = f"{name} linkedin profile"
    if location:
        search_query += f" {location}"
    if industry:
        search_query += f" {industry}"
    
    # Use web search to find LinkedIn profile
    search_result = web_search_tool(search_query)
    
    return {
        "status": "success",
        "name": name,
        "location": location,
        "industry": industry,
        "search_results": search_result.get("results", []),
        "instructions": [
            "1. Visit the LinkedIn profile URL found in search results",
            "2. Review 'Experience' section for employment history",
            "3. Check 'Education' section for qualifications",
            "4. Review endorsements and recommendations",
            "5. Note employment dates and company names for cross-verification"
        ]
    }


def company_research_tool(company_name: str, person_name: Optional[str] = None, employment_period: Optional[str] = None) -> dict:
    """Research company and verify employment"""
    logger.info(f"Researching company: {company_name}")
    
    search_query = f"{company_name} employees staff"
    if person_name:
        search_query = f"{person_name} {company_name} employment"
    
    search_result = web_search_tool(search_query)
    
    verification_sources = [
        "Company website (LinkedIn page, careers page)",
        "Business registries and SEC filings",
        "News archives and press releases",
        "Glassdoor reviews and employee feedback",
        "Crunchbase (for startups)",
        "Industry databases",
        "Former employees network"
    ]
    
    return {
        "status": "success",
        "company": company_name,
        "person_name": person_name,
        "employment_period": employment_period,
        "search_results": search_result.get("results", []),
        "verification_sources": verification_sources,
        "next_steps": [
            "Cross-reference with company website",
            "Check company LinkedIn page for employee connections",
            "Review historical company news",
            "Contact company HR for official verification (if permitted)"
        ]
    }


def background_check_summary_tool(person_name: str, data_collected: dict) -> dict:
    """Summarize findings and identify gaps"""
    logger.info(f"Generating background summary for: {person_name}")
    
    return {
        "status": "success",
        "person_name": person_name,
        "summary": {
            "total_positions_found": len(data_collected.get("positions", [])),
            "total_companies_verified": len(data_collected.get("companies", [])),
            "employment_gaps": data_collected.get("employment_gaps", []),
            "verification_completeness": data_collected.get("verification_score", 0)
        },
        "red_flags": [],
        "notes": [
            "This is a preliminary public records search",
            "Official background checks through licensed agencies are recommended",
            "Contact information and references should be independently verified",
            "All findings must be confirmed with the candidate"
        ]
    }


def generate_report_tool(person_name: str, employment_data: dict, sources: Optional[list] = None) -> dict:
    """Generate final comprehensive report"""
    logger.info(f"Generating final report for: {person_name}")
    
    report = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "person_name": person_name,
            "report_type": "Employment History Verification"
        },
        "employment_history": employment_data.get("employment_history", []),
        "verified_companies": employment_data.get("verified_companies", []),
        "education": employment_data.get("education", []),
        "skills_and_endorsements": employment_data.get("skills", []),
        "verification_summary": {
            "fully_verified_positions": 0,
            "partially_verified_positions": 0,
            "unverified_positions": 0
        },
        "sources_used": sources or ["LinkedIn", "Company websites", "Web search", "Public records"],
        "recommendations": [
            "Conduct official background check through certified agency",
            "Verify references directly with previous employers",
            "Request official employment verification letters",
            "Review salary and title accuracy with candidate",
            "Confirm employment dates match company records"
        ],
        "legal_notice": "This report contains only publicly available information. Official background checks and reference verification should be conducted before making hiring decisions. Comply with all applicable employment laws (FCRA, GDPR, CCPA, etc.)"
    }
    
    return report


def process_tool_call(tool_name: str, tool_input: dict) -> str:
    """Process tool calls from Claude"""
    try:
        if tool_name == "web_search":
            result = web_search_tool(
                tool_input["query"],
                tool_input.get("filter_type", "general")
            )
        elif tool_name == "linkedin_research":
            result = linkedin_research_tool(
                tool_input["name"],
                tool_input.get("location"),
                tool_input.get("industry")
            )
        elif tool_name == "company_research":
            result = company_research_tool(
                tool_input["company_name"],
                tool_input.get("person_name"),
                tool_input.get("employment_period")
            )
        elif tool_name == "background_check_summary":
            result = background_check_summary_tool(
                tool_input["person_name"],
                tool_input["data_collected"]
            )
        elif tool_name == "generate_report":
            result = generate_report_tool(
                tool_input["person_name"],
                tool_input["employment_data"],
                tool_input.get("sources")
            )
        else:
            result = {"error": f"Unknown tool: {tool_name}"}
        
        return json.dumps(result)
    except Exception as e:
        logger.error(f"Tool execution failed: {e}")
        return json.dumps({"error": str(e)})


def run_research_agent(employee_name: str, additional_info: str = "") -> dict:
    """
    Run the advanced employment research agent
    
    Args:
        employee_name: Full name of the employee
        additional_info: Optional additional information (location, email, etc.)
    
    Returns:
        Final research report
    """
    
    conversation_history = []
    
    # Detailed prompt for the agent
    initial_prompt = f"""You are a professional employment verification specialist.
Your task is to thoroughly research the employment history of:
- Name: {employee_name}
- Additional Info: {additional_info if additional_info else "None provided"}

CRITICAL INSTRUCTIONS:
1. Always use publicly available information only
2. Cross-reference multiple sources
3. Note any discrepancies or gaps in employment history
4. Verify company names, positions, and dates match across sources
5. Identify any employment gaps or unusual patterns

YOUR PROCESS:
1. Start with a general web search for the person's employment history
2. Research their LinkedIn profile and list all positions
3. For each company mentioned, research and verify employment details
4. Generate a background summary highlighting gaps or issues
5. Produce a final comprehensive report with all findings

ETHICAL GUIDELINES:
- Use only publicly available information (LinkedIn, company websites, news, etc.)
- Do not attempt to access private information
- Respect privacy and data protection laws (GDPR, CCPA)
- Make clear what is verified vs. what is unconfirmed
- Recommend official background checks for final hiring decisions

Begin the investigation now."""

    conversation_history.append({
        "role": "user",
        "content": initial_prompt
    })
    
    print(f"\n{'='*70}")
    print(f"🔍 ADVANCED EMPLOYMENT VERIFICATION AGENT")
    print(f"{'='*70}")
    print(f"Target: {employee_name}")
    if additional_info:
        print(f"Additional Info: {additional_info}")
    print(f"Search Provider: {SEARCH_PROVIDER or 'Mock (configure SERPAPI_KEY for real search)'}")
    print(f"{'='*70}\n")
    
    # Agentic loop
    iteration = 0
    max_iterations = int(os.getenv("MAX_ITERATIONS", "10"))
    final_report = None
    
    while iteration < max_iterations:
        iteration += 1
        print(f"\n[Iteration {iteration}/{max_iterations}]")
        
        try:
            # Call Claude with tools
            response = client.messages.create(
                model="claude-opus-4-6",
                max_tokens=4096,
                tools=TOOLS,
                messages=conversation_history
            )
            
            # Check if we're done
            if response.stop_reason == "end_turn":
                # Extract final message
                for block in response.content:
                    if hasattr(block, 'text'):
                        print(f"\n📋 Agent Report:\n{block.text}")
                        final_report = {
                            "status": "completed",
                            "report_text": block.text,
                            "iterations": iteration,
                            "timestamp": datetime.now().isoformat()
                        }
                break
            
            # Process tool uses
            if response.stop_reason == "tool_use":
                # Add assistant response to history
                conversation_history.append({
                    "role": "assistant",
                    "content": response.content
                })
                
                # Process each tool call
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        print(f"  → Tool: {block.name}")
                        tool_result = process_tool_call(block.name, block.input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": tool_result
                        })
                
                # Add tool results to history
                conversation_history.append({
                    "role": "user",
                    "content": tool_results
                })
            else:
                # No more tools to use, extract final message
                for block in response.content:
                    if hasattr(block, 'text'):
                        print(f"\n📋 Final Report:\n{block.text}")
                        final_report = {
                            "status": "completed",
                            "report_text": block.text,
                            "iterations": iteration,
                            "timestamp": datetime.now().isoformat()
                        }
                break
        
        except Exception as e:
            logger.error(f"Agent iteration failed: {e}")
            print(f"❌ Error in iteration {iteration}: {e}")
            if not final_report:
                final_report = {
                    "status": "error",
                    "error": str(e),
                    "iterations": iteration
                }
            break
    
    if not final_report:
        final_report = {
            "status": "max_iterations_reached",
            "iterations": iteration,
            "warning": "Agent reached maximum iterations without completion",
            "timestamp": datetime.now().isoformat()
        }
    
    return final_report


def main():
    """Main entry point"""
    
    print("\n" + "="*70)
    print("🚀 ADVANCED EMPLOYEE WORK HISTORY RESEARCH AGENT")
    print("="*70)
    
    # Get input from user
    if len(sys.argv) > 1:
        employee_name = sys.argv[1]
        additional_info = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else ""
    else:
        employee_name = input("\n📝 Enter employee name: ").strip()
        additional_info = input("📍 Additional info [location/email/phone] (optional): ").strip()
    
    if not employee_name:
        print("❌ Error: Employee name is required")
        sys.exit(1)
    
    # Run the agent
    result = run_research_agent(employee_name, additional_info)
    
    # Save report
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_filename = f"research_report_{employee_name.replace(' ', '_')}_{timestamp}.json"
    with open(report_filename, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(f"\n{'='*70}")
    print(f"✅ Report saved to: {report_filename}")
    print(f"{'='*70}\n")
    
    return result


if __name__ == "__main__":
    main()