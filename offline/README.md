# Offline index builder

Open [run.ipynb](./run.ipynb) to run either build interactively. The setup cell
loads `offline/.env` for `GOOGLE_GEMINI_API_KEY` without overriding an
existing environment variable. From the repository root, launch it with:

```sh
uv run --project offline --with jupyterlab jupyter lab offline/run.ipynb
```

## Wiki embedding pipeline

Set `GOOGLE_GEMINI_API_KEY` and call the pipeline with a configured Gemini
client and wiki endpoint:

```python
import os

from google import genai

from offline.mediawiki import MediaWikiBridgeConfig
from offline.pipeline import OfflinePipeline, WikiCorpusPipelineConfig

config = WikiCorpusPipelineConfig(
    mediaWiki=MediaWikiBridgeConfig(apiUrl="https://labs-mc.com/w/api.php"),
)
with genai.Client(api_key=os.environ["GOOGLE_GEMINI_API_KEY"]) as client:
    OfflinePipeline.runWikiCorpus(config, client)
```

By default, the wiki pipeline uses `gemini-embedding-001` with
`RETRIEVAL_DOCUMENT`, requests 25 chunks at a time, and waits one second
between Gemini requests. Override these settings with `EmbeddingConfig`.

The pipeline writes `wiki.db` in the current directory unless `databasePath`
is set. The `wiki_chunks` table contains a zero-based integer `id`, the chunk
`text`, and an `embedding` BLOB. The BLOB stores an L2-normalized,
little-endian `float32` vector (768 dimensions by default); decode it with
`numpy.frombuffer(blob, dtype="<f4")`. Use the same model and dimensions for
retrieval. A successful rerun replaces the table's rows rather than appending
duplicates. Progress bars report wiki batches fetched and chunks written.

## Semantic cache pipeline

Provide a JSON file with one entry per answer and one or more question phrasings:

```json
[
  {
    "questions": ["Where is spawn?", "How do I get to spawn?"],
    "answer": "Use /spawn."
  }
]
```

Run the cache build separately from the wiki build:

```python
import os
from pathlib import Path

from google import genai

from offline.pipeline import OfflinePipeline, SemanticCachePipelineConfig

config = SemanticCachePipelineConfig(inputPath=Path("semantic_cache.json"))
with genai.Client(api_key=os.environ["GOOGLE_GEMINI_API_KEY"]) as client:
    OfflinePipeline.runSemanticCache(config, client)
```

The build writes `semantic_cache.db` by default. Each question gets its own
`SEMANTIC_SIMILARITY` embedding in `questions(id, text, embedding, answer_id)`.
All phrasings in one group point to the same row in
`answers(id, text, verified)`. Imported answers use `verified=1`; the schema
also permits `0` for unverified answers. Embeddings use the same normalized
little-endian `float32` format as the wiki build. The progress bar counts
questions written. A successful rerun replaces the cache; a failed build
preserves the previous rows.

## Existing index builder

From this directory, run `uv run mclabs-index --help` to see the available
options. The builder does not start a server or require either other application.

Set `GOOGLE_GEMINI_API_KEY`, `GOOGLE_EMBEDDING_MODEL`, and
`GOOGLE_EMBEDDING_DIMENSIONS` in the environment. Use the same embedding model
and dimensions as the backend.

```sh
uv run mclabs-index --data-dir ../data --wiki --help-qa ../helpqa/help_dump_good.log
```

Use `--wiki`, `--help-qa FILE`, or both to rebuild the main index. This
replaces the main index and document JSON; include every source you want in
that index. Use `--semantic-cache FILE` to build the separate cache from a
JSON file containing question/answer pairs. Relative cache filenames are
resolved against the data directory.

Artifacts are written to `<data-dir>/embeddings/`. The data directory
defaults to `RAILWAY_DATA_DIRECTORY` if set, otherwise `data` relative to
the current directory.
