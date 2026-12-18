# jsondiff-path

Compare two JSON documents and print every structural difference with its dotted path. Key order is ignored; `--ignore-keys` drops volatile fields before the walk.

```sh
python -m jsondiff a.json b.json --ignore-keys ts,updated_at
```

Each line of output is one change: `+ path = value`, `- path = value`, or `~ path: old -> new`. Exit code 1 means differences were found, 2 means a document could not be parsed.

Run the tests with `python -m unittest discover -s tests`.
