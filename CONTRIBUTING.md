# Contributing

Follow `docs/authoring-guide.md` for course material, and `docs/python-version-policy.md` for statements about versions and CPython.

Before you submit a change, run:

```bash
uv run python tools/validate.py
```

To check only the contracts, run `uv run python tools/check_labs.py`, with a folder if you want to check only that part. When you write or change a contract, run it once with `--full` as well.

If you link to the source of CPython, also run `uv run python tools/check_sources.py`, which needs the network.

A contribution is complete when its reference, contract, mutants, claims, questions and documentation examples pass on every supported version. A new or changed contract needs a mutant for each mistake that it is meant to catch.

Do not call a prompt a reported interview question of a company without a dated source that can be checked. Use the company-inspired format instead.
