"""
MC-Labs Backend - RAG - Generative Manager
Author: @cmh02

Submits text prompts to the configured Gemini model.
"""

from google.genai import Client, types

from backend.config import GenerationConfiguration


class GenerativeManager:
	"""Gemini utilities for generating text in the online pipeline."""

	@staticmethod
	def prompt(client: Client, text: str, config: GenerationConfiguration) -> str:
		"""Generate Text

		Args:
		    client (Client): Configured Gemini client owned by the caller.
		    text (str): Prompt to send to Gemini.
		    config (GenerationConfiguration): Model and optional generation settings.

		Returns:
		    str: Non-blank response text with surrounding whitespace removed.

		Raises:
		    ValueError: The prompt is blank or Gemini returns no response text.
		    google.genai.errors.APIError: Gemini rejects the generation request.
		"""
		if not text.strip():
			raise ValueError("The provided prompt cannot be empty !")

		response = client.models.generate_content(
			model=config.model_name,
			contents=text,
			config=types.GenerateContentConfig(
				temperature=config.temperature,
				max_output_tokens=config.max_output_tokens,
			),
		)
		answer = (response.text or "").strip()
		if not answer:
			raise ValueError("Gemini returned no answer text !")
		return answer
