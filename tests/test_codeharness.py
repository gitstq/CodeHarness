"""
Unit tests for CodeHarness.
"""

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from codeharness.config import Config, DEFAULT_CONFIG, TOKEN_COSTS
from codeharness.backends import Message, TokenUsage, LLMResponse, OpenAIBackend, AnthropicBackend, OllamaBackend, get_backend
from codeharness.tools import ToolExecutor, TOOL_DEFINITIONS
from codeharness.session import SessionManager, Session
from codeharness.plugins import PluginManager, BasePlugin
from codeharness.agent import Agent


class TestConfig:
    """Tests for configuration management."""

    def test_default_config(self):
        config = Config()
        assert config.backend == "openai"
        assert config.model == "gpt-4o-mini"
        assert config.max_tokens == 4096
        assert config.temperature == 0.7

    def test_env_override(self):
        os.environ["CODEHARNESS_BACKEND"] = "ollama"
        os.environ["CODEHARNESS_MODEL"] = "llama3"
        try:
            config = Config()
            assert config.backend == "ollama"
            assert config.model == "llama3"
        finally:
            del os.environ["CODEHARNESS_BACKEND"]
            del os.environ["CODEHARNESS_MODEL"]

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "config.json")
            config = Config()
            config.set("backend", "anthropic")
            config.set("model", "claude-haiku-4-20250414")
            config.save(config_path)

            loaded = Config(config_path=config_path)
            assert loaded.backend == "anthropic"
            assert loaded.model == "claude-haiku-4-20250414"

    def test_get_token_cost(self):
        config = Config()
        cost = config.get_token_cost("gpt-4o-mini")
        assert cost["input"] == 0.00015
        assert cost["output"] == 0.0006

    def test_nested_get_set(self):
        config = Config()
        config.set("backends.ollama.base_url", "http://custom:11434")
        assert config.get("backends.ollama.base_url") == "http://custom:11434"


class TestBackends:
    """Tests for LLM backends."""

    def test_get_backend_openai(self):
        backend = get_backend("openai", api_key="test", model="gpt-4o-mini")
        assert isinstance(backend, OpenAIBackend)
        assert backend.api_key == "test"

    def test_get_backend_anthropic(self):
        backend = get_backend("anthropic", api_key="test")
        assert isinstance(backend, AnthropicBackend)

    def test_get_backend_ollama(self):
        backend = get_backend("ollama", base_url="http://localhost:11434")
        assert isinstance(backend, OllamaBackend)

    def test_get_backend_invalid(self):
        with pytest.raises(ValueError):
            get_backend("invalid")

    def test_message_dataclass(self):
        msg = Message(role="user", content="Hello")
        assert msg.role == "user"
        assert msg.content == "Hello"
        assert msg.tool_calls is None

    def test_token_usage(self):
        usage = TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150)
        d = usage.to_dict()
        assert d["prompt_tokens"] == 100
        assert d["total_tokens"] == 150

    def test_llm_response(self):
        resp = LLMResponse(content="Hello", model="gpt-4o-mini")
        assert resp.content == "Hello"
        assert resp.error is None


class TestTools:
    """Tests for built-in tools."""

    def test_tool_definitions(self):
        assert len(TOOL_DEFINITIONS) == 6
        names = [t["function"]["name"] for t in TOOL_DEFINITIONS]
        assert "file_read" in names
        assert "file_write" in names
        assert "shell_exec" in names
        assert "project_scan" in names

    def test_file_write_and_read(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            executor = ToolExecutor(working_dir=tmpdir)
            test_file = os.path.join(tmpdir, "test.txt")

            # Write
            result = executor.execute("file_write", {
                "path": test_file,
                "content": "Hello, World!",
            })
            assert "Successfully wrote" in result

            # Read
            result = executor.execute("file_read", {"path": test_file})
            assert "Hello, World!" in result

    def test_file_list(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            executor = ToolExecutor(working_dir=tmpdir)
            # Create some files
            Path(tmpdir, "a.py").touch()
            Path(tmpdir, "b.py").touch()

            result = executor.execute("file_list", {"path": tmpdir})
            assert "a.py" in result
            assert "b.py" in result

    def test_file_not_found(self):
        executor = ToolExecutor()
        result = executor.execute("file_read", {"path": "/nonexistent/file.txt"})
        assert "Error" in result

    def test_shell_exec(self):
        executor = ToolExecutor()
        result = executor.execute("shell_exec", {"command": "echo hello"})
        assert "hello" in result

    def test_dangerous_command_blocked(self):
        executor = ToolExecutor()
        result = executor.execute("shell_exec", {"command": "rm -rf /"})
        assert "Blocked" in result

    def test_project_scan(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            Path(tmpdir, "README.md").write_text("# Test Project")
            Path(tmpdir, "main.py").write_text("print('hello')")
            Path(tmpdir, "src").mkdir()
            Path(tmpdir, "src", "app.py").write_text("# app")

            executor = ToolExecutor(working_dir=tmpdir)
            result = executor.execute("project_scan", {"path": tmpdir})
            assert "README.md" in result
            assert "main.py" in result

    def test_search_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            Path(tmpdir, "test.py").write_text("def hello(): pass\ndef world(): pass")
            Path(tmpdir, "other.py").write_text("# no match here")

            executor = ToolExecutor(working_dir=tmpdir)
            result = executor.execute("search_files", {"pattern": "def", "path": tmpdir})
            assert "def hello" in result
            assert "def world" in result


class TestSession:
    """Tests for session management."""

    def test_create_session(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = SessionManager(session_dir=tmpdir)
            session = manager.create_session("Test Session")
            assert session.title == "Test Session"
            assert session.id.startswith("session_")

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = SessionManager(session_dir=tmpdir)
            session = manager.create_session("Test")
            manager.add_message("user", "Hello", session)
            manager.add_message("assistant", "Hi there!", session)
            manager.save_session(session)

            loaded = manager.get_session(session.id)
            assert loaded is not None
            assert loaded.title == "Test"
            assert len(loaded.messages) == 2

    def test_list_sessions(self):
        import time
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = SessionManager(session_dir=tmpdir)
            manager.create_session("Session 1")
            manager.save_session()
            time.sleep(1.1)  # Ensure unique session IDs
            manager.create_session("Session 2")
            manager.save_session()

            sessions = manager.list_sessions()
            assert len(sessions) == 2

    def test_delete_session(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = SessionManager(session_dir=tmpdir)
            session = manager.create_session("To Delete")
            manager.save_session(session)

            assert manager.delete_session(session.id) is True
            assert manager.get_session(session.id) is None

    def test_cost_tracking(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = SessionManager(session_dir=tmpdir)
            session = manager.create_session("Cost Test")

            usage = TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150)
            manager.add_cost_record(usage, "gpt-4o-mini", {"input": 0.00015, "output": 0.0006}, session)

            assert session.total_tokens == 150
            assert session.total_cost > 0


class TestPlugins:
    """Tests for plugin system."""

    def test_plugin_manager_empty(self):
        manager = PluginManager()
        assert manager.plugin_count == 0
        assert manager.list_plugins() == []

    def test_base_plugin_interface(self):
        class DummyPlugin(BasePlugin):
            @property
            def name(self): return "dummy"
            @property
            def description(self): return "A dummy plugin"
            def get_tool_definitions(self): return []
            def execute_tool(self, tool_name, arguments): return "ok"

        plugin = DummyPlugin()
        assert plugin.name == "dummy"
        plugin.on_session_start({})
        plugin.on_session_end({})


class TestAgent:
    """Tests for the core agent."""

    def test_agent_creation(self):
        config = Config()
        agent = Agent(config)
        assert agent.config.backend == "openai"

    def test_agent_status(self):
        config = Config()
        agent = Agent(config)
        status = agent.get_status()
        assert "backend" in status
        assert "model" in status

    def test_switch_backend(self):
        config = Config()
        agent = Agent(config)
        result = agent.switch_backend("ollama")
        assert "ollama" in result
        assert agent.config.backend == "ollama"

    def test_switch_model(self):
        config = Config()
        agent = Agent(config)
        result = agent.switch_model("gpt-4o")
        assert "gpt-4o" in result

    def test_cost_summary(self):
        config = Config()
        agent = Agent(config)
        summary = agent.get_cost_summary()
        assert "Cost Summary" in summary


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
