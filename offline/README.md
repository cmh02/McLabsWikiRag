# Offline index builder

## Wiki embedding pipeline

Set `GOOGLE_GEMINI_API_KEY` and call the pipeline with a configured Gemini
client and wiki endpoint:

```python
import os

from google import genai

from offline.mediawiki import MediaWikiBridgeConfig
from offline.pipeline import OfflinePipeline, OfflinePipelineConfig

config = OfflinePipelineConfig(
    mediaWiki=MediaWikiBridgeConfig(apiUrl="https://labs-mc.com/w/api.php"),
)
with genai.Client(api_key=os.environ["GOOGLE_GEMINI_API_KEY"]) as client:
    OfflinePipeline.run(config, client)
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
