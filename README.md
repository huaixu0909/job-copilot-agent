# job-copilot-agent

A Day 1 starter project for learning AI agent development with the OpenAI Agents SDK.

## Goal

Build a simple agent that:

1. reads a job description,
2. extracts likely skill requirements,
3. compares them with a candidate profile,
4. returns a short gap analysis.

## Project Structure

```text
app/
  agent.py
  main.py
  tools.py
README.md
```

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install openai-agents
$env:OPENAI_API_KEY="sk-..."
python -m app.main
```

## What This Project Demonstrates

- local function tools
- agent instructions
- tool-based workflow
- simple job requirement extraction
- simple candidate gap analysis

## Suggested Next Steps

- add a web UI with Streamlit
- save outputs to JSON
- add tests
- replace keyword extraction with a stronger structured-output workflow
