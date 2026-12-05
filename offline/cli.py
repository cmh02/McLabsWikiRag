"""Command-line entry point for offline index builds."""

import argparse
import logging
import os

from google import genai

from .docfetch import MCL_WikiEmbedder


def main() -> None:
	"""Build the requested document index, semantic cache, or both."""

	parser = argparse.ArgumentParser(description="Build the MCLabs RAG index artifacts.")
	parser.add_argument("--wiki", action="store_true", help="Include pages from the MCLabs wiki.")
	parser.add_argument("--help-qa", help="Include Q&A entries from this log file.")
	parser.add_argument(
		"--semantic-cache",
		metavar="FILE",
		help="Build the semantic cache from this JSON file, relative to the data directory.",
	)
	parser.add_argument("--data-dir", default=os.getenv("RAILWAY_DATA_DIRECTORY", "data"))
	parser.add_argument("--embedding-model", default=os.getenv("GOOGLE_EMBEDDING_MODEL"))
	parser.add_argument(
		"--embedding-dimensions", type=int, default=os.getenv("GOOGLE_EMBEDDING_DIMENSIONS")
	)
	args = parser.parse_args()

	if not (args.wiki or args.help_qa or args.semantic_cache):
		parser.error("choose at least one source: --wiki, --help-qa, or --semantic-cache")
	api_key = os.getenv("GOOGLE_GEMINI_API_KEY")
	if not api_key:
		parser.error("set GOOGLE_GEMINI_API_KEY before building an index")
	if not args.embedding_model:
		parser.error("provide --embedding-model or set GOOGLE_EMBEDDING_MODEL")
	if args.embedding_dimensions is None or args.embedding_dimensions <= 0:
		parser.error("provide positive --embedding-dimensions or set GOOGLE_EMBEDDING_DIMENSIONS")

	logging.basicConfig(level=logging.INFO)
	with genai.Client(api_key=api_key) as client:
		embedder = MCL_WikiEmbedder(client, args.data_dir, args.embedding_model, args.embedding_dimensions)
		if args.wiki:
			embedder.fetchAndEmbedWiki()
		if args.help_qa:
			embedder.fetchAndEmbedHelpQuestions(args.help_qa)
		if args.wiki or args.help_qa:
			embedder.saveIndexAndDocuments()
		if args.semantic_cache:
			embedder.fetchAndEmbedSemanticCache(args.semantic_cache)
