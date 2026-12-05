# Offline index builder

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
