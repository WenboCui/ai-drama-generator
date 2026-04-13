"""Abstract base class for LLM providers."""
from abc import ABC, abstractmethod
from pydantic import BaseModel


class LLMProviderInterface(ABC):
    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[BaseModel],
        images: list[bytes] | None = None,
    ) -> BaseModel:
        """Call LLM and return structured output conforming to output_schema."""
        ...

    @abstractmethod
    def chat(
        self,
        system_prompt: str,
        messages: list[dict],
        output_schema: type[BaseModel] | None = None,
        images: list[bytes] | None = None,
    ) -> str | BaseModel:
        """Multi-turn conversation. Returns string if no schema, BaseModel if schema provided."""
        ...
