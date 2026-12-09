"""
MC-Labs Backend - RAG - Generative Manager
Author: @cmh02

Submits text prompts to the configured Gemini model.
"""

import logging
logger = logging.getLogger(__name__)

from typing import Literal

from google.genai import Client, types
from pydantic import BaseModel, Field, ValidationError

from backend.config import GenerationConfiguration


GenerativeStatus = Literal["ANSWERED", "UNSURE"]
class GenerativeResponse(BaseModel):
	"""Structured answer grounded in the retrieved wiki excerpts."""

	status: GenerativeStatus = Field(
		description="Use UNSURE if the wiki excerpts do not directly support an answer."
	)
	answer: str = Field(
		description="Concise answer grounded in the wiki excerpts, or an empty string if UNSURE."
	)


class GenerativeManager:
	"""Gemini utilities for generating text in the online pipeline."""

	@staticmethod
	def prompt(
		client: Client, text: str, config: GenerationConfiguration, systemInstruction: str,
	) -> GenerativeResponse:
		"""Generate a Structured Wiki Answer

		Args:
		    client (Client): Configured Gemini client owned by the caller.
		    text (str): Prompt to send to Gemini.
		    config (GenerationConfiguration): Model and optional generation settings.
		    systemInstruction (str): Trusted instructions, separate from the prompt data.

		Returns:
		    GenerativeResponse: A trimmed answer or an UNSURE result with no answer.
		        Missing, malformed, or truncated output is treated as UNSURE.

		Raises:
		    ValueError: The prompt is blank.
		    google.genai.errors.APIError: Gemini rejects the generation request.
		"""
		if not text.strip():
			raise ValueError("The provided prompt cannot be empty !")

		response = client.models.generate_content(
			model=config.model_name,
			contents=text,
			config=types.GenerateContentConfig(
				system_instruction=systemInstruction,
				response_mime_type="application/json",
				response_schema=GenerativeResponse,
				temperature=None if config.model_name == "gemini-3.5-flash-lite" else config.temperature,
				max_output_tokens=config.max_output_tokens,
			),
		)
		if response.candidates and response.candidates[0].finish_reason == types.FinishReason.MAX_TOKENS:
			logger.warning("Gemini exhausted the output token budget for a wiki answer")
			return GenerativeResponse(status="UNSURE", answer="")

		try:
			parsed = GenerativeResponse.model_validate_json(response.text or "")
		except ValidationError:
			logger.warning("Gemini returned an invalid structured wiki answer")
			return GenerativeResponse(status="UNSURE", answer="")

		answer = parsed.answer.strip()
		if parsed.status == "UNSURE" or not answer:
			return GenerativeResponse(status="UNSURE", answer="")
		return GenerativeResponse(status="ANSWERED", answer=answer)
