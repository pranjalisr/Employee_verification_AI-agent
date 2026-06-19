#!/usr/bin/env python3
"""
Employee Work History Research Agent - DeepSeek Version

This script helps create an employment research/verification report using:
- Local mock research tools
- DeepSeek Chat API
- Public-information-only, ethical verification framing

Required .env:
DEEPSEEK_API_KEY=your_deepseek_api_key_here
"""

import os
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

import requests
from dotenv import load_dotenv


# ------------------------------------------------------------
# Load environment variables
# ------------------------------------------------------------

# This tries to load .env from:
# 1. current folder
# 2. parent folder
# This helps when you run the script from employee_research_agent/
current_dir = Path(__file__).resolve().parent
project_root = current_dir.parent

env_paths = [
    current_dir / ".env",
    project_root / ".env",
]

for env_path in env_paths:
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)
        break
else:
    load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_API_URL = "https://api.deepseek.com/v1"

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")

if not SERPAPI_API_KEY:
    raise ValueError(
        "SERPAPI_API_KEY is missing. Add it to your .env file like:\n"
        "SERPAPI_API_KEY=your_serpapi_key_here"
    )

if not DEEPSEEK_API_KEY:
    raise ValueError(
        "DEEPSEEK_API_KEY is missing. Add it to your .env file like:\n"
        "DEEPSEEK_API_KEY=your_api_key_here"
    )


# ------------------------------------------------------------
# Local research tools
# ------------------------------------------------------------

def web_search_tool(query: str) -> Dict[str, Any]:
    """
    Real web search using SerpAPI Google Search.
    """
    url = "https://serpapi.com/search.json"

    params = {
        "engine": "google",
        "q": query,
        "api_key": SERPAPI_API_KEY,
        "num": 5,
        "hl": "en",
        "gl": "in",
    }

    try:
        response = requests.get(url, params=params, timeout=60)
        response.raise_for_status()
        data = response.json()

        organic_results = data.get("organic_results", [])

        cleaned_results = []

        for item in organic_results[:5]:
            cleaned_results.append(
                {
                    "title": item.get("title"),
                    "link": item.get("link"),
                    "source": item.get("source"),
                    "snippet": item.get("snippet"),
                    "date": item.get("date"),
                }
            )

        return {
            "status": "success",
            "tool": "serpapi_google_search",
            "query": query,
            "results_count": len(cleaned_results),
            "results": cleaned_results,
        }

    except requests.exceptions.HTTPError as e:
        return {
            "status": "error",
            "tool": "serpapi_google_search",
            "query": query,
            "error": str(e),
            "response": response.text if "response" in locals() else None,
        }

    except requests.exceptions.RequestException as e:
        return {
            "status": "error",
            "tool": "serpapi_google_search",
            "query": query,
            "error": str(e),
        }


def linkedin_search_tool(name: str, location: Optional[str] = None) -> Dict[str, Any]:
    """
    Mock LinkedIn/public profile search tool.

    This does NOT scrape LinkedIn.
    It only provides verification guidance.
    """
    location_text = f" in {location}" if location else ""

    return {
        "status": "success",
        "tool": "linkedin_search",
        "name": name,
        "location": location,
        "data": {
            "message": (
                f"Manually check public professional profiles for {name}{location_text}. "
                "Compare profile roles, company names, dates, and education with the resume."
            )
        },
        "verification_steps": [
            "Search the candidate name on LinkedIn or other public professional sites.",
            "Check whether the profile photo/name/location match the candidate.",
            "Compare company names and dates with the resume.",
            "Look for endorsements, activity, recommendations, or mutual connections.",
            "Do not rely only on LinkedIn for final verification.",
        ],
        "note": (
            "LinkedIn data should be handled ethically. Do not scrape private data. "
            "Use only public information or official API access where allowed."
        ),
    }


def company_verification_tool(
    company_name: str,
    person_name: Optional[str] = None
) -> Dict[str, Any]:
    """
    Mock company verification tool.
    """
    person_text = f" for {person_name}" if person_name else ""

    return {
        "status": "success",
        "tool": "company_verification",
        "company": company_name,
        "person_name": person_name,
        "verification_sources": [
            "Official company website",
            "Company HR/contact page",
            "Business registration records",
            "News archives",
            "Professional networks",
            "Reference checks",
            "Offer letter / relieving letter / experience letter",
        ],
        "data": {
            "message": (
                f"Company '{company_name}'{person_text} should be verified through "
                "official company sources and employment documentation."
            )
        },
        "note": (
            "This tool does not confirm actual employment. It only lists valid "
            "verification methods."
        ),
    }


def compile_local_report(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compile gathered local data before sending to DeepSeek.
    """
    return {
        "generated_at": datetime.now().isoformat(),
        "candidate": data.get("employee_name"),
        "additional_info": data.get("additional_info"),
        "research_sources_used": [
            "Real Google Search via SerpAPI",
            "Manual/public professional profile verification guidance",
            "Company verification guidance",
        ],
        "gathered_data": data,
        "verification_limitations": [
            "Google Search is connected through SerpAPI.",
            "No private employment database is accessed.",
            "No LinkedIn scraping is performed.",
            "Search results are public web signals, not official employment verification.",
            "Final verification requires official documents, HR checks, reference checks, or background verification.",
        ],
    }


# ------------------------------------------------------------
# DeepSeek API call
# ------------------------------------------------------------

def call_deepseek(prompt: str) -> str:
    """
    Call DeepSeek Chat Completions API.
    """
    url = f"{DEEPSEEK_API_URL}/chat/completions"

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an ethical employment verification research assistant. "
                    "You must not invent facts. Use only the provided gathered data. "
                    "Clearly separate verified information, unverified signals, and "
                    "recommended next steps. Keep the tone professional and recruiter-friendly."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "temperature": 0.2,
        "max_tokens": 3000,
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=60,
        )

        response.raise_for_status()

        response_json = response.json()
        return response_json["choices"][0]["message"]["content"]

    except requests.exceptions.HTTPError as e:
        error_text = ""
        try:
            error_text = response.text
        except Exception:
            pass

        raise RuntimeError(
            f"DeepSeek API HTTP error: {e}\n"
            f"Response body: {error_text}"
        )

    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"DeepSeek API request failed: {e}")

    except KeyError:
        raise RuntimeError(
            "Unexpected DeepSeek API response format. Full response:\n"
            f"{response.text}"
        )


# ------------------------------------------------------------
# Main research agent
# ------------------------------------------------------------

def run_research_agent(
    employee_name: str,
    additional_info: str = ""
) -> Dict[str, Any]:
    """
    Run the employment research agent using local tools + DeepSeek.
    """

    print("\n" + "=" * 60)
    print("EMPLOYMENT RESEARCH AGENT STARTED")
    print("=" * 60)
    print(f"Target: {employee_name}")

    if additional_info:
        print(f"Additional Info: {additional_info}")

    print("=" * 60 + "\n")

    # Step 1: Gather local/mock research data
    print("[Step 1] Running local research tools...")

    web_query = f'"{employee_name}" {additional_info} LinkedIn GitHub company employment'
    linkedin_location = additional_info if additional_info else None

    web_result = web_search_tool(web_query)
    linkedin_result = linkedin_search_tool(employee_name, linkedin_location)

    # Optional company verification placeholder
    # Since we do not know company name yet, we only include general guidance.
    company_result = {
        "status": "not_run",
        "tool": "company_verification",
        "reason": "No specific company name was provided.",
        "suggestion": (
            "Provide company name in additional info to verify it more directly."
        ),
    }

    gathered_data = {
        "employee_name": employee_name,
        "additional_info": additional_info,
        "web_search_result": web_result,
        "linkedin_search_result": linkedin_result,
        "company_verification_result": company_result,
    }

    local_report = compile_local_report(gathered_data)

    print("[Step 2] Sending gathered data to DeepSeek...")

    prompt = f"""
Create a structured employment research report for the following candidate.

Candidate Name:
{employee_name}

Additional Information:
{additional_info if additional_info else "None provided"}

Gathered Tool Data:
{json.dumps(local_report, indent=2)}

Important rules:
1. Do not invent employment history.
2. Do not claim employment is verified unless the data proves it.
3. Clearly mark all findings as verified, unverified, or requiring manual check.
4. Mention that Google Search is connected through SerpAPI, but the results are public web signals only and not official employment verification.
5. Give practical next steps for a recruiter.
6. Keep the report professional and easy to read.

Report format:
- Candidate Name
- Research Summary
- Public Information Signals
- Employment Verification Status
- Gaps / Missing Information
- Risk Notes
- Recommended Next Steps
- Final Recruiter-Friendly Summary
"""

    report_text = call_deepseek(prompt)

    final_report = {
        "status": "completed",
        "employee_name": employee_name,
        "additional_info": additional_info,
        "report": report_text,
        "raw_gathered_data": gathered_data,
        "generated_at": datetime.now().isoformat(),
    }

    print("\n" + "=" * 60)
    print("AGENT FINAL RESPONSE")
    print("=" * 60)
    print(report_text)
    print("=" * 60 + "\n")

    return final_report


# ------------------------------------------------------------
# CLI entry point
# ------------------------------------------------------------

def main() -> Dict[str, Any]:
    """
    Main entry point.
    """

    print("\n" + "=" * 60)
    print("EMPLOYEE WORK HISTORY RESEARCH AGENT - DEEPSEEK")
    print("=" * 60)

    if len(sys.argv) > 1:
        employee_name = sys.argv[1]
        additional_info = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else ""
    else:
        employee_name = input("\nEnter employee name: ").strip()
        additional_info = input(
            "Additional info like location/company/email [optional]: "
        ).strip()

    if not employee_name:
        print("Error: Employee name is required.")
        sys.exit(1)

    result = run_research_agent(employee_name, additional_info)

    safe_name = employee_name.replace(" ", "_").replace("/", "_")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"research_report_{safe_name}_{timestamp}.json"

    output_path = Path.cwd() / report_filename

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Report saved to: {output_path}")

    return result


if __name__ == "__main__":
    main()