# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import shlex
import shutil
from pathlib import Path

from google.adk.agents import Agent, LoopAgent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import exit_loop
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.genai import types
from mcp import StdioServerParameters

from app.prompts import (
    COORDINATOR_INSTRUCTION,
    MODELER_INSTRUCTION,
    VISUAL_REVIEWER_INSTRUCTION,
)

MODEL = "gemini-4-argon"
COORDINATOR_MODEL = os.getenv("COORDINATOR_MODEL", "gemini-4-argon")
MODELER_MODEL = os.getenv("MODELER_MODEL", "gemini-4-carbon")
REVIEWER_MODEL = os.getenv("REVIEWER_MODEL", "gemini-4-hydrogen")


def _resolve_uvx_command() -> str:
    """Resolve the uvx executable, falling back to ~/.local/bin on Windows."""
    configured = os.getenv("BLENDER_MCP_COMMAND")
    if configured:
        return configured
    found = shutil.which("uvx")
    if found:
        return found
    local_uvx = Path.home() / ".local" / "bin" / ("uvx.exe" if os.name == "nt" else "uvx")
    if local_uvx.exists():
        return str(local_uvx)
    return "uvx"


def _create_blender_mcp_toolset() -> McpToolset:
    """Create the McpToolset connected to the local Blender MCP server."""
    args_str = os.getenv("BLENDER_MCP_ARGS", "blender-mcp")
    args = shlex.split(args_str)
    mcp_env = {
        **os.environ,
        "BLENDER_HOST": os.getenv("BLENDER_HOST", "localhost"),
        "BLENDER_PORT": os.getenv("BLENDER_PORT", "9876"),
    }
    return McpToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(
                command=_resolve_uvx_command(),
                args=args,
                env=mcp_env,
            ),
            timeout=30.0,
        )
    )


def _gemini_model(model_name: str) -> Gemini:
    return Gemini(
        model=model_name,
        retry_options=types.HttpRetryOptions(attempts=3),
    )


blender_mcp = _create_blender_mcp_toolset()

modeler = Agent(
    name="modeler",
    model=_gemini_model(MODELER_MODEL),
    description="Builds and refines stylized/voxel 3D models in Blender using bpy/bmesh via MCP.",
    instruction=MODELER_INSTRUCTION,
    tools=[blender_mcp],
    output_key="modeling_result",
)

visual_reviewer = Agent(
    name="visual_reviewer",
    model=_gemini_model(REVIEWER_MODEL),
    description="Captures Front/Side/Back views in Blender, compares against reference images, and approves or requests fixes.",
    instruction=VISUAL_REVIEWER_INSTRUCTION,
    tools=[blender_mcp, exit_loop],
    output_key="review_feedback",
)

modeling_loop = LoopAgent(
    name="modeling_loop",
    description="Iteratively builds and visually verifies the 3D model in Blender until it matches the reference.",
    sub_agents=[modeler, visual_reviewer],
    max_iterations=5,
)

root_agent = Agent(
    # Keep in sync with create_params.root_agent_name in agents-cli-manifest.yaml:
    # telemetry reports this name as gen_ai.agent.name, and agents-cli reports the
    # manifest's value. Renaming the agent only here makes the two disagree, and
    # anything selecting traces by name stops finding this agent's.
    name="blender_3d_agent",
    model=_gemini_model(COORDINATOR_MODEL),
    instruction=COORDINATOR_INSTRUCTION,
    sub_agents=[modeling_loop],
)

app = App(
    root_agent=root_agent,
    name="app",
)
