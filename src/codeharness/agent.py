"""
Core Agent engine for CodeHarness.

Orchestrates the interaction between LLM backends, tools,
session management, and the user interface.
"""

import json
import re
import sys
from typing import Any, Dict, List, Optional

from .backends import BaseBackend, Message, get_backend, LLMResponse
from .config import Config
from .session import SessionManager
from .tools import ToolExecutor, TOOL_DEFINITIONS
from .plugins import PluginManager


class Agent:
    """Core coding agent that orchestrates LLM interactions and tool execution."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.session_manager = SessionManager(
            self.config.get("session_dir", ".codeharness/sessions")
        )
        self.plugin_manager = PluginManager(
            [self.config.get("plugin_dir", ".codeharness/plugins")]
        )
        self.tool_executor = ToolExecutor(
            working_dir=".",
            max_file_size=self.config.get("context_max_file_size", 50000),
        )
        self._backend: Optional[BaseBackend] = None
        self._total_cost = 0.0
        self._total_tokens = 0

        # Load plugins
        self.plugin_manager.load_all()

    def _get_backend(self) -> BaseBackend:
        """Get or create the LLM backend."""
        if self._backend is None:
            self._backend = get_backend(
                self.config.backend,
                api_key=self.config.api_key,
                base_url=self.config.base_url,
                model=self.config.model,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
            )
        return self._backend

    def _get_all_tools(self) -> List[Dict]:
        """Get all available tool definitions (built-in + plugins)."""
        tools = list(TOOL_DEFINITIONS)
        tools.extend(self.plugin_manager.get_all_tool_definitions())
        return tools

    def _execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Execute a tool by name."""
        # Try plugin tools first
        result = self.plugin_manager.execute_tool(tool_name, arguments)
        if result is not None:
            return result

        # Fall back to built-in tools
        return self.tool_executor.execute(tool_name, arguments)

    def _process_tool_calls(self, tool_calls: List[Dict]) -> List[Message]:
        """Process tool calls from the LLM response."""
        messages = []
        for tool_call in tool_calls:
            func = tool_call.get("function", {})
            tool_name = func.get("name", "")
            try:
                arguments = json.loads(func.get("arguments", "{}"))
            except json.JSONDecodeError:
                arguments = {}

            # Execute the tool
            result = self._execute_tool(tool_name, arguments)

            # Add tool result message
            messages.append(Message(
                role="tool",
                content=result,
                tool_call_id=tool_call.get("id", ""),
                name=tool_name,
            ))

        return messages

    def chat(self, user_message: str, session_id: Optional[str] = None) -> str:
        """Send a user message and get the agent's response."""
        # Get or create session
        session = None
        if session_id:
            session = self.session_manager.get_session(session_id)
        if session is None:
            session = self.session_manager.current_session
        if session is None:
            session = self.session_manager.create_session()

        # Add user message to session
        self.session_manager.add_message("user", user_message, session)

        # Build message history
        messages = self.session_manager.get_messages(session)

        # Get tools
        tools = self._get_all_tools()

        # Call LLM
        backend = self._get_backend()
        response = backend.chat(
            messages=messages,
            tools=tools,
            system_prompt=self.config.system_prompt,
        )

        if response.error:
            error_msg = f"⚠️ LLM Error: {response.error}"
            self.session_manager.add_message("assistant", error_msg, session)
            self.session_manager.save_session(session)
            return error_msg

        # Track cost
        if self.config.get("cost_tracking", True):
            cost_rates = self.config.get_token_cost(response.model)
            self.session_manager.add_cost_record(response.usage, response.model, cost_rates, session)
            self._total_cost += (
                response.usage.prompt_tokens / 1000 * cost_rates.get("input", 0) +
                response.usage.completion_tokens / 1000 * cost_rates.get("output", 0)
            )
            self._total_tokens += response.usage.total_tokens

        # Handle tool calls
        if response.messages and response.messages[0].tool_calls:
            assistant_msg = response.messages[0]
            self.session_manager.add_message("assistant", assistant_msg.content or "[tool calls]", session)

            # Process tool calls
            tool_result_messages = self._process_tool_calls(assistant_msg.tool_calls)

            # Send tool results back to LLM
            all_messages = messages + response.messages + tool_result_messages
            follow_up = backend.chat(
                messages=all_messages,
                tools=tools,
                system_prompt=self.config.system_prompt,
            )

            if follow_up.content:
                self.session_manager.add_message("assistant", follow_up.content, session)

                # Track follow-up cost
                if self.config.get("cost_tracking", True):
                    cost_rates = self.config.get_token_cost(follow_up.model)
                    self.session_manager.add_cost_record(follow_up.usage, follow_up.model, cost_rates, session)
                    self._total_cost += (
                        follow_up.usage.prompt_tokens / 1000 * cost_rates.get("input", 0) +
                        follow_up.usage.completion_tokens / 1000 * cost_rates.get("output", 0)
                    )
                    self._total_tokens += follow_up.usage.total_tokens

                self.session_manager.save_session(session)
                return follow_up.content

            self.session_manager.save_session(session)
            return "Tools executed successfully."

        # No tool calls, just return the response
        self.session_manager.add_message("assistant", response.content, session)
        self.session_manager.save_session(session)
        return response.content

    def start_session(self, title: str = "") -> str:
        """Start a new session and return its ID."""
        session = self.session_manager.create_session(title=title)
        self.session_manager.save_session(session)
        return session.id

    def switch_backend(self, backend_name: str, model: Optional[str] = None) -> str:
        """Switch to a different LLM backend."""
        available = ["openai", "anthropic", "ollama"]
        if backend_name not in available:
            return f"Unknown backend: {backend_name}. Available: {', '.join(available)}"

        self.config.set("backend", backend_name)
        if model:
            self.config.set("model", model)

        self._backend = None  # Force re-creation
        return f"Switched to {backend_name}" + (f" ({model})" if model else "")

    def switch_model(self, model: str) -> str:
        """Switch to a different model within the current backend."""
        self.config.set("model", model)
        self._backend = None
        return f"Switched to model: {model}"

    def list_models(self) -> List[str]:
        """List available models for the current backend."""
        backend = self._get_backend()
        return backend.list_models()

    def get_status(self) -> Dict[str, Any]:
        """Get current agent status."""
        session = self.session_manager.current_session
        return {
            "backend": self.config.backend,
            "model": self.config.model,
            "session_id": session.id if session else None,
            "session_title": session.title if session else None,
            "total_cost_usd": round(self._total_cost, 6),
            "total_tokens": self._total_tokens,
            "plugins_loaded": self.plugin_manager.plugin_count,
            "tools_available": len(self._get_all_tools()),
        }

    def get_cost_summary(self) -> str:
        """Get a formatted cost summary."""
        session = self.session_manager.current_session
        lines = [
            "💰 Cost Summary",
            "=" * 40,
            f"  Current session: {session.title if session else 'None'}",
            f"  Session cost: ${session.total_cost:.6f}" if session else "  Session cost: $0.000000",
            f"  Session tokens: {session.total_tokens:,}" if session else "  Session tokens: 0",
            f"  Total cost (all time): ${self._total_cost:.6f}",
            f"  Total tokens (all time): {self._total_tokens:,}",
            f"  Current model: {self.config.model}",
        ]
        return "\n".join(lines)
