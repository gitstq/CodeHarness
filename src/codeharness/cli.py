"""
Command-line interface for CodeHarness.

Provides a rich terminal UI for interacting with the AI coding agent.
"""

import os
import sys
import json
import signal
from pathlib import Path

from . import __version__
from .config import Config
from .agent import Agent


def _print_banner():
    """Print the CodeHarness banner."""
    banner = r"""
╔══════════════════════════════════════════════════╗
║                                                  ║
║   🐴 CodeHarness v{version:<20s}          ║
║   Lightweight Multi-Backend AI Coding Agent     ║
║                                                  ║
╚══════════════════════════════════════════════════╝
""".format(version=__version__)
    print(banner)


def _print_help():
    """Print help information."""
    help_text = """
📋 Available Commands:
  /help          - Show this help message
  /status        - Show current agent status
  /cost          - Show cost summary
  /backend       - Switch LLM backend (openai/anthropic/ollama)
  /model         - Switch model within current backend
  /models        - List available models
  /session       - Start a new session
  /sessions      - List saved sessions
  /clear         - Clear conversation history
  /config        - Show current configuration
  /save          - Save current configuration
  /plugins       - List loaded plugins
  /quit          - Exit CodeHarness
  /exit          - Exit CodeHarness

💡 Tips:
  - Use natural language to ask coding questions
  - The agent can read/write files, run commands, and scan projects
  - Use /backend ollama to switch to local models (no API key needed)
  - Set OPENAI_API_KEY or ANTHROPIC_API_KEY environment variables
"""
    print(help_text)


def _print_status(agent: Agent):
    """Print agent status."""
    status = agent.get_status()
    print("\n📊 Agent Status")
    print("=" * 50)
    print(f"  Backend:        {status['backend']}")
    print(f"  Model:          {status['model']}")
    print(f"  Session:        {status['session_title'] or 'None'}")
    print(f"  Total Cost:     ${status['total_cost_usd']:.6f}")
    print(f"  Total Tokens:   {status['total_tokens']:,}")
    print(f"  Plugins:        {status['plugins_loaded']}")
    print(f"  Tools:          {status['tools_available']}")
    print()


def _run_interactive(config: Config):
    """Run CodeHarness in interactive mode."""
    _print_banner()

    # Create agent
    agent = Agent(config)

    # Check API key
    if not agent.config.api_key and agent.config.backend != "ollama":
        print(f"⚠️  No API key set for {agent.config.backend} backend.")
        print(f"   Set {agent.config.backend.upper()}_API_KEY environment variable")
        print(f"   Or use: /backend ollama (for local models)")
        print()

    # Start initial session
    agent.start_session("Interactive Session")
    print("🚀 CodeHarness ready! Type /help for commands.\n")

    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        print("\n\n👋 Goodbye! Session saved.")
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    while True:
        try:
            user_input = input("🐴> ").strip()
        except EOFError:
            print("\n👋 Goodbye!")
            break

        if not user_input:
            continue

        # Handle commands
        if user_input.startswith("/"):
            parts = user_input.split(maxsplit=1)
            cmd = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""

            if cmd in ("/quit", "/exit"):
                print("👋 Goodbye! Session saved.")
                break

            elif cmd == "/help":
                _print_help()

            elif cmd == "/status":
                _print_status(agent)

            elif cmd == "/cost":
                print(agent.get_cost_summary())

            elif cmd == "/backend":
                if not args:
                    print(f"Current backend: {agent.config.backend}")
                    print("Usage: /backend <openai|anthropic|ollama>")
                else:
                    backend_name = args.strip().lower()
                    model_arg = None
                    if " " in backend_name:
                        backend_name, model_arg = backend_name.split(maxsplit=1)
                    result = agent.switch_backend(backend_name, model_arg)
                    print(result)

            elif cmd == "/model":
                if not args:
                    print(f"Current model: {agent.config.model}")
                    print("Usage: /model <model-name>")
                else:
                    result = agent.switch_model(args.strip())
                    print(result)

            elif cmd == "/models":
                models = agent.list_models()
                if models:
                    print(f"Available models for {agent.config.backend}:")
                    for m in models[:20]:
                        print(f"  • {m}")
                else:
                    print(f"No models found. Make sure the {agent.config.backend} API is accessible.")

            elif cmd == "/session":
                title = args.strip() or "New Session"
                sid = agent.start_session(title)
                print(f"✅ Started new session: {sid} ({title})")

            elif cmd == "/sessions":
                sessions = agent.session_manager.list_sessions()
                if not sessions:
                    print("No saved sessions.")
                else:
                    print(f"📚 Saved Sessions ({len(sessions)}):")
                    for s in sessions[:10]:
                        print(f"  • {s['title']} | {s['message_count']} msgs | ${s['total_cost']:.4f}")

            elif cmd == "/clear":
                agent.start_session("Cleared Session")
                print("✅ Conversation history cleared.")

            elif cmd == "/config":
                cfg = config.to_dict()
                # Mask API keys
                for backend in cfg.get("backends", {}).values():
                    if isinstance(backend, dict) and "api_key" in backend:
                        key = backend["api_key"]
                        if key:
                            backend["api_key"] = key[:4] + "..." + key[-4:] if len(key) > 8 else "***"
                print(json.dumps(cfg, indent=2, ensure_ascii=False))

            elif cmd == "/save":
                config.save()
                print("✅ Configuration saved.")

            elif cmd == "/plugins":
                plugins = agent.plugin_manager.list_plugins()
                if not plugins:
                    print("No plugins loaded.")
                else:
                    print(f"🧩 Plugins ({len(plugins)}):")
                    for p in plugins:
                        print(f"  • {p['name']}: {p['description']}")

            else:
                print(f"❓ Unknown command: {cmd}. Type /help for available commands.")

        else:
            # Regular chat message
            try:
                response = agent.chat(user_input)
                print(f"\n🤖 {response}\n")
            except KeyboardInterrupt:
                print("\n⏹️ Interrupted.")
            except Exception as e:
                print(f"\n❌ Error: {str(e)}\n")


def _run_prompt(config: Config, prompt: str):
    """Run a single prompt and exit."""
    agent = Agent(config)
    agent.start_session("Prompt Session")
    response = agent.chat(prompt)
    print(response)


def _run_init(config_path: str):
    """Initialize CodeHarness configuration."""
    config = Config()
    config_dir = Path(config_path).parent
    config_dir.mkdir(parents=True, exist_ok=True)
    config.save(config_path)
    print(f"✅ Configuration initialized at: {config_path}")
    print("\nNext steps:")
    print("  1. Edit the config file to set your API key")
    print("  2. Or set environment variables:")
    print("     export OPENAI_API_KEY='your-key'")
    print("     export ANTHROPIC_API_KEY='your-key'")
    print("  3. Run: codeharness")


def main():
    """Main entry point for CodeHarness CLI."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="codeharness",
        description="CodeHarness - Lightweight Multi-Backend AI Coding Agent Engine",
    )
    parser.add_argument("-v", "--version", action="version", version=f"CodeHarness v{__version__}")
    parser.add_argument("-p", "--prompt", type=str, help="Run a single prompt and exit")
    parser.add_argument("-c", "--config", type=str, help="Path to configuration file")
    parser.add_argument("--init", action="store_true", help="Initialize configuration file")
    parser.add_argument("--backend", type=str, choices=["openai", "anthropic", "ollama"],
                        help="LLM backend to use")
    parser.add_argument("--model", type=str, help="Model to use")
    parser.add_argument("-s", "--session", type=str, help="Resume a specific session")

    args = parser.parse_args()

    # Load configuration
    config = Config(config_path=args.config)

    # Apply CLI overrides
    if args.backend:
        config.set("backend", args.backend)
    if args.model:
        config.set("model", args.model)

    # Handle commands
    if args.init:
        config_path = args.config or str(Path.cwd() / ".codeharness" / "config.json")
        _run_init(config_path)
        return

    if args.prompt:
        _run_prompt(config, args.prompt)
        return

    # Default: interactive mode
    _run_interactive(config)


if __name__ == "__main__":
    main()
