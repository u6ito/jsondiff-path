# jsondiff-path

Compare two JSON documents and print every structural difference with its dotted path. Key order is ignored.

```sh
python -m jsondiff a.json b.json --ignore-keys ts
```

Each line of output is one change: `+ path = value`, `- path = value`, or `~ path: old -> new`.
