"""
LLM Backend implementations for CodeHarness.

Provides unified interface for multiple LLM providers:
- OpenAI (GPT-4o, GPT-4, GPT-3.5)
- Anthropic (Claude)
- Ollama (Local models)
"""

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


@dataclass
class Message:
    """Represents a chat message."""
    role: str
    content: str
    tool_calls: Optional[List[Dict]] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None


@dataclass
class TokenUsage:
    """Tracks token usage for cost calculation."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def to_dict(self) -> Dict[str, int]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass
class LLMResponse:
    """Represents an LLM response."""
    content: str = ""
    messages: List[Message] = field(default_factory=list)
    usage: TokenUsage = field(default_factory=TokenUsage)
    raw: Optional[Dict] = None
    error: Optional[str] = None
    model: str = ""


class BaseBackend(ABC):
    """Abstract base class for LLM backends."""

    def __init__(self, api_key: str = "", base_url: str = "", model: str = "",
                 max_tokens: int = 4096, temperature: float = 0.7):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

    @abstractmethod
    def chat(self, messages: List[Message], tools: Optional[List[Dict]] = None,
             system_prompt: str = "") -> LLMResponse:
        """Send a chat completion request."""
        pass

    @abstractmethod
    def list_models(self) -> List[str]:
        """List available models."""
        pass

    def _make_request(self, url: str, headers: Dict, payload: Dict,
                      timeout: int = 120) -> Optional[Dict]:
        """Make an HTTP request to the LLM API."""
        if not HAS_REQUESTS:
            return {"error": "requests library not installed. Run: pip install requests"}

        try:
            resp = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            if resp.status_code == 200:
                return resp.json()
            else:
                error_detail = ""
                try:
                    error_detail = resp.json().get("error", {}).get("message", resp.text)
                except Exception:
                    error_detail = resp.text[:200]
                return {"error": f"API error {resp.status_code}: {error_detail}"}
        except requests.exceptions.Timeout:
            return {"error": "Request timed out. Try increasing timeout or using a faster model."}
        except requests.exceptions.ConnectionError:
            return {"error": f"Cannot connect to {url}. Check your network or API endpoint."}
        except Exception as e:
            return {"error": f"Request failed: {str(e)}"}


class OpenAIBackend(BaseBackend):
    """OpenAI API backend (also compatible with OpenAI-compatible APIs)."""

    def chat(self, messages: List[Message], tools: Optional[List[Dict]] = None,
             system_prompt: str = "") -> LLMResponse:
        """Send a chat completion request to OpenAI."""
        api_messages = []
        if system_prompt:
            api_messages.append({"role": "system", "content": system_prompt})

        for msg in messages:
            m = {"role": msg.role, "content": msg.content}
            if msg.tool_calls:
                m["tool_calls"] = msg.tool_calls
            if msg.tool_call_id:
                m["tool_call_id"] = msg.tool_call_id
            if msg.name:
                m["name"] = msg.name
            api_messages.append(m)

        payload = {
            "model": self.model,
            "messages": api_messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }
        if tools:
            payload["tools"] = tools

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        url = f"{self.base_url}/chat/completions"
        result = self._make_request(url, headers, payload)

        if result and "error" in result:
            return LLMResponse(error=result["error"], model=self.model)

        if not result or "choices" not in result:
            return LLMResponse(error="Invalid response from API", model=self.model)

        choice = result["choices"][0]
        usage_data = result.get("usage", {})

        response_messages = []
        assistant_msg = Message(
            role="assistant",
            content=choice["message"].get("content", ""),
            tool_calls=choice["message"].get("tool_calls"),
        )
        response_messages.append(assistant_msg)

        return LLMResponse(
            content=choice["message"].get("content", ""),
            messages=response_messages,
            usage=TokenUsage(
                prompt_tokens=usage_data.get("prompt_tokens", 0),
                completion_tokens=usage_data.get("completion_tokens", 0),
                total_tokens=usage_data.get("total_tokens", 0),
            ),
            raw=result,
            model=self.model,
        )

    def list_models(self) -> List[str]:
        """List available OpenAI models."""
        headers = {"Authorization": f"Bearer {self.api_key}"}
        url = f"{self.base_url}/models"
        result = self._make_request(url, headers, {}, timeout=30)
        if result and "data" in result:
            return sorted([m["id"] for m in result["data"]], reverse=True)
        return []


class AnthropicBackend(BaseBackend):
    """Anthropic Claude API backend."""

    def chat(self, messages: List[Message], tools: Optional[List[Dict]] = None,
             system_prompt: str = "") -> LLMResponse:
        """Send a chat completion request to Anthropic."""
        api_messages = []
        for msg in messages:
            m = {"role": msg.role, "content": msg.content}
            api_messages.append(m)

        payload = {
            "model": self.model,
            "messages": api_messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }
        if system_prompt:
            payload["system"] = system_prompt
        if tools:
            # Convert OpenAI tool format to Anthropic format
            anthropic_tools = []
            for tool in tools:
                if tool.get("type") == "function":
                    anthropic_tools.append({
                        "name": tool["function"]["name"],
                        "description": tool["function"].get("description", ""),
                        "input_schema": tool["function"].get("parameters", {"type": "object", "properties": {}}),
                    })
            if anthropic_tools:
                payload["tools"] = anthropic_tools

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "anthropic-dangerous-direct-browser-access": "true",
        }

        url = f"{self.base_url}/messages"
        result = self._make_request(url, headers, payload)

        if result and "error" in result:
            return LLMResponse(error=result["error"], model=self.model)

        if not result or "content" not in result:
            return LLMResponse(error="Invalid response from Anthropic API", model=self.model)

        content_parts = result["content"]
        text_content = ""
        for part in content_parts:
            if part.get("type") == "text":
                text_content += part.get("text", "")

        usage_data = result.get("usage", {})
        response_messages = [Message(role="assistant", content=text_content)]

        return LLMResponse(
            content=text_content,
            messages=response_messages,
            usage=TokenUsage(
                prompt_tokens=usage_data.get("input_tokens", 0),
                completion_tokens=usage_data.get("output_tokens", 0),
                total_tokens=usage_data.get("input_tokens", 0) + usage_data.get("output_tokens", 0),
            ),
            raw=result,
            model=self.model,
        )

    def list_models(self) -> List[str]:
        """Anthropic doesn't have a public models endpoint, return known models."""
        return ["claude-sonnet-4-20250514", "claude-haiku-4-20250414",
                "claude-3-5-sonnet-20241022", "claude-3-5-haiku-20241022"]


class OllamaBackend(BaseBackend):
    """Ollama local model backend."""

    def chat(self, messages: List[Message], tools: Optional[List[Dict]] = None,
             system_prompt: str = "") -> LLMResponse:
        """Send a chat completion request to Ollama."""
        api_messages = []
        if system_prompt:
            api_messages.append({"role": "system", "content": system_prompt})

        for msg in messages:
            api_messages.append({"role": msg.role, "content": msg.content})

        payload = {
            "model": self.model,
            "messages": api_messages,
            "stream": False,
            "options": {
                "num_predict": self.max_tokens,
                "temperature": self.temperature,
            },
        }

        headers = {"Content-Type": "application/json"}
        url = f"{self.base_url}/api/chat"
        result = self._make_request(url, headers, payload)

        if result and "error" in result:
            return LLMResponse(error=result["error"], model=self.model)

        if not result or "message" not in result:
            return LLMResponse(error="Invalid response from Ollama", model=self.model)

        content = result["message"].get("content", "")
        eval_count = result.get("eval_count", 0)
        prompt_eval_count = result.get("prompt_eval_count", 0)

        response_messages = [Message(role="assistant", content=content)]

        return LLMResponse(
            content=content,
            messages=response_messages,
            usage=TokenUsage(
                prompt_tokens=prompt_eval_count,
                completion_tokens=eval_count,
                total_tokens=prompt_eval_count + eval_count,
            ),
            raw=result,
            model=self.model,
        )

    def list_models(self) -> List[str]:
        """List available Ollama models."""
        headers = {"Content-Type": "application/json"}
        url = f"{self.base_url}/api/tags"
        result = self._make_request(url, headers, {}, timeout=10)
        if result and "models" in result:
            return sorted([m["name"] for m in result["models"]])
        return []


def get_backend(backend_name: str, **kwargs) -> BaseBackend:
    """Factory function to create a backend instance."""
    backends = {
        "openai": OpenAIBackend,
        "anthropic": AnthropicBackend,
        "ollama": OllamaBackend,
    }
    if backend_name not in backends:
        raise ValueError(
            f"Unknown backend: {backend_name}. Available: {', '.join(backends.keys())}"
        )
    return backends[backend_name](**kwargs)
