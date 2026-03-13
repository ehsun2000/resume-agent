"""
Tool implementations for the Resume Agent.
Each tool maps to a function called by the LLM via tool-use.
"""

import json
from typing import Any


def get_skills(resume: dict, category: str = "all") -> dict:
    """
    Return skills from resume, optionally filtered by category.
    category: 'all' | 'languages' | 'frameworks' | 'infrastructure' |
              'databases' | 'ai_ml' | 'tools'
    """
    skills = resume.get("skills", {})
    if category == "all":
        return skills
    if category in skills:
        return {category: skills[category]}
    # fuzzy match
    for key in skills:
        if category.lower() in key.lower():
            return {key: skills[key]}
    return {"error": f"Category '{category}' not found. Available: {list(skills.keys())}"}


def get_experience(resume: dict, company: str = "all") -> list[dict] | dict:
    """
    Return work experience, optionally filtered by company name.
    """
    experience = resume.get("experience", [])
    if company == "all":
        return experience
    matches = [e for e in experience if company.lower() in e["company"].lower()]
    if matches:
        return matches
    return {"error": f"No experience found for '{company}'."}


def generate_cover_letter(resume: dict, job_description: str, tone: str = "professional") -> str:
    """
    Generate a tailored cover letter given a job description.
    Returns a prompt string — the LLM will complete this as a tool result.
    This tool returns structured context so the main loop can render the letter.
    """
    name = resume.get("name", "Candidate")
    title = resume.get("title", "")
    summary = resume.get("summary", "")
    top_exp = resume.get("experience", [{}])[0]
    skills_flat = []
    for v in resume.get("skills", {}).values():
        skills_flat.extend(v)

    context = {
        "instruction": (
            f"Write a {tone} cover letter for the following job. "
            "Use the candidate's background below. Be specific, concise (3 paragraphs), "
            "and match keywords from the JD."
        ),
        "candidate": {
            "name": name,
            "title": title,
            "summary": summary,
            "most_recent_role": f"{top_exp.get('title')} at {top_exp.get('company')}",
            "key_skills": skills_flat[:12],
        },
        "job_description": job_description,
    }
    return json.dumps(context, indent=2)


# Tool schemas for the OpenAI tool-calling API
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_skills",
            "description": "Retrieve skills from the resume. Can filter by category (languages, frameworks, infrastructure, databases, ai_ml, tools) or return all.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Skill category to filter by. Use 'all' for everything.",
                        "default": "all",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_experience",
            "description": "Retrieve work experience entries. Can filter by company name or return all.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company": {
                        "type": "string",
                        "description": "Company name to filter by. Use 'all' for all entries.",
                        "default": "all",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_cover_letter",
            "description": "Generate a tailored cover letter given a job description. Call this when the user provides a JD and asks for a cover letter.",
            "parameters": {
                "type": "object",
                "properties": {
                    "job_description": {
                        "type": "string",
                        "description": "The full job description text.",
                    },
                    "tone": {
                        "type": "string",
                        "description": "Tone of the letter: 'professional', 'enthusiastic', or 'concise'.",
                        "default": "professional",
                    },
                },
                "required": ["job_description"],
            },
        },
    },
]


def dispatch(name: str, args: dict, resume: dict) -> Any:
    """Route a tool call by name to the correct function."""
    if name == "get_skills":
        return get_skills(resume, **args)
    elif name == "get_experience":
        return get_experience(resume, **args)
    elif name == "generate_cover_letter":
        return generate_cover_letter(resume, **args)
    else:
        return {"error": f"Unknown tool: {name}"}
