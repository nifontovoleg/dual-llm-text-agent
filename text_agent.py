import os
from typing import Any, Dict, List, Literal

import anthropic
from openai import OpenAI

from load_env import load_env

load_env()

Mode = Literal["thinking", "regular"]


class TextAgent:
    """Агент для диалога с поддержкой думающей (Claude) и обычной (OpenAI) модели."""

    def __init__(
        self,
        api_key: str | None = None,
        mode: Mode = "thinking",
        model: str | None = None,
    ):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "API ключ не найден. Укажите api_key или задайте OPENAI_API_KEY в .env"
            )

        self.mode = mode
        self.system_prompt = "Ты полезный ассистент."
        self.conversation_history: List[Dict[str, Any]] = []

        if mode == "thinking":
            self.model = model or "claude-sonnet-4-5"
            self.anthropic_client = anthropic.Anthropic(
                api_key=self.api_key,
                base_url="https://api.proxyapi.ru/anthropic",
            )
            self.openai_client = None
        else:
            self.model = model or "o4-mini"
            self.anthropic_client = None
            self.openai_client = OpenAI(
                api_key=self.api_key,
                base_url="https://api.proxyapi.ru/openai/v1",
            )

    @staticmethod
    def _supports_temperature(model: str) -> bool:
        name = model.lower()
        return not (name.startswith("o1") or name.startswith("o3") or name.startswith("o4"))

    def add_message(self, role: str, content: str | List[Dict[str, Any]]) -> None:
        self.conversation_history.append({"role": role, "content": content})

    def generate_response(
        self,
        user_message: str,
        *,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        if system_prompt is not None:
            self.system_prompt = system_prompt

        if self.mode == "thinking":
            return self._generate_thinking_response(user_message, max_tokens=max_tokens)

        return self._generate_regular_response(
            user_message,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def _generate_thinking_response(
        self,
        user_message: str,
        *,
        max_tokens: int | None = None,
    ) -> str:
        self.conversation_history.append({"role": "user", "content": user_message})

        response = self.anthropic_client.messages.create(
            model=self.model,
            system=self.system_prompt,
            thinking={
                "type": "enabled",
                "budget_tokens": 1500,
            },
            max_tokens=max_tokens or 2000,
            messages=self.conversation_history,
        )

        self.conversation_history.append(
            {
                "role": "assistant",
                "content": self._anthropic_blocks_to_dicts(response.content),
            }
        )
        return self._format_thinking_response(response)

    def _generate_regular_response(
        self,
        user_message: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        if self.system_prompt and not any(
            msg["role"] == "system" for msg in self.conversation_history
        ):
            self.add_message("system", self.system_prompt)

        self.add_message("user", user_message)

        kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": self.conversation_history,
        }
        if self._supports_temperature(self.model):
            kwargs["temperature"] = temperature
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        response = self.openai_client.chat.completions.create(**kwargs)

        assistant_message = response.choices[0].message.content or ""
        self.add_message("assistant", assistant_message)
        return assistant_message

    @staticmethod
    def _anthropic_blocks_to_dicts(content: Any) -> List[Dict[str, Any]]:
        blocks: List[Dict[str, Any]] = []
        for block in content:
            if block.type == "thinking":
                blocks.append(
                    {
                        "type": "thinking",
                        "thinking": block.thinking,
                        "signature": block.signature,
                    }
                )
            elif block.type == "text":
                blocks.append({"type": "text", "text": block.text})
        return blocks

    @staticmethod
    def _format_thinking_response(response: Any) -> str:
        lines: List[str] = []

        for block in response.content:
            if block.type == "thinking":
                lines.extend(
                    [
                        "=== Размышление ===",
                        block.thinking,
                        "",
                    ]
                )
            elif block.type == "text":
                lines.extend(
                    [
                        "=== Ответ ===",
                        block.text,
                    ]
                )

        return "\n".join(lines)

    def clear_history(self) -> None:
        self.conversation_history = []


def choose_mode() -> Mode:
    print("Выберите режим работы:")
    print("  1 — Думающая модель (Claude) [по умолчанию]")
    print("  2 — Обычная модель (OpenAI)")
    print()

    choice = input("Режим [1]: ").strip() or "1"
    if choice == "2":
        return "regular"
    return "thinking"


if __name__ == "__main__":
    mode = choose_mode()
    agent = TextAgent(mode=mode)

    mode_label = "Claude" if mode == "thinking" else "OpenAI"
    print(f"\nДиалог с {mode_label} (пустой ввод — выход)\n")

    while True:
        user_input = input("Вы: ").strip()
        if not user_input:
            break

        reply = agent.generate_response(user_input)
        print(f"\n{reply}\n")
