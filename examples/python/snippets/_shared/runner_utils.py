# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Shared runner utilities for ADK snippet examples.

Provides common boilerplate for creating sessions, runners, and interacting
with agents so that individual snippet files can focus on the code that is
unique to each example.
"""

import asyncio
from typing import Optional

from google.adk.agents import BaseAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types


async def setup_session_and_runner(
    agent: BaseAgent,
    app_name: str,
    user_id: str,
    session_id: str,
    state: Optional[dict] = None,
):
    """Create an InMemorySessionService, a session, and a Runner.

    Returns:
        A ``(session, runner)`` tuple.
    """
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id,
        state=state,
    )
    runner = Runner(
        agent=agent,
        app_name=app_name,
        session_service=session_service,
    )
    return session, runner


async def call_agent_async(
    query: str,
    agent: BaseAgent,
    app_name: str,
    user_id: str,
    session_id: str,
):
    """Send *query* to *agent* using an in-memory session and print the response."""
    content = types.Content(role="user", parts=[types.Part(text=query)])
    _, runner = await setup_session_and_runner(
        agent=agent,
        app_name=app_name,
        user_id=user_id,
        session_id=session_id,
    )
    events = runner.run_async(
        user_id=user_id,
        session_id=session_id,
        new_message=content,
    )

    async for event in events:
        if event.is_final_response():
            final_response = event.content.parts[0].text
            print("Agent Response: ", final_response)


def call_agent(
    query: str,
    runner: Runner,
    user_id: str,
    session_id: str,
):
    """Synchronous helper that sends *query* via ``runner.run`` and prints the response."""
    content = types.Content(role="user", parts=[types.Part(text=query)])
    events = runner.run(
        user_id=user_id,
        session_id=session_id,
        new_message=content,
    )

    print("USER:", query)
    for event in events:
        if event.is_final_response():
            final_response = event.content.parts[0].text
            print("AGENT:", final_response)


def run_main(main_coro):
    """Run an async *main_coro*, gracefully handling an already-running event loop (Colab/Jupyter)."""
    try:
        asyncio.run(main_coro)
    except RuntimeError as e:
        if "cannot be called from a running event loop" in str(e):
            print(
                "\nRunning in an existing event loop (like Colab/Jupyter)."
            )
            print("Please run `await main()` in a notebook cell instead.")
        else:
            raise
