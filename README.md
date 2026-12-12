# Blender 3D AI Agent

Autonomous AI agent built with Google ADK for 3D Blender workflows via MCP.

**Stack:** `Python 3.11+ · Google ADK · FastAPI · A2A SDK · MCP`

---

## Overview

An AI agent built with Google's Agent Development Kit (ADK) that integrates with Blender via MCP (Model Context Protocol) to automate 3D scene inspection, modeling, and asset generation workflows.

## Key Features

- Built on `google-adk` with MCP and A2A SDK support
- FastAPI / aiohttp server endpoints with OpenTelemetry & Cloud Logging hooks
- Automated test suite with `pytest`

## Setup & Usage

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e .
pytest
```

## Transparency & Scope

Experimental AI agent project for 3D automation.
