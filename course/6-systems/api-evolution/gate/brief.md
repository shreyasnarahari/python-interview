# Gate: is this a minor release?

`shelf_old.py` next to this brief is version 1.4 of a library. `changes.toml` lists ten changes, each with a note from the change log and the exact replacement in the code. Together they make the next version. The author wants to call it 1.5: "nothing here breaks anything".

You review the release. Do not change either file.

**1. The verdicts.** Fill in `VERDICTS`: one `Verdict` for each of the ten ids. `breaking` says whether a user who follows the documentation of 1.4 can be broken by this change alone. The documentation is what the docstrings say. `reason` says why, in at least 40 characters: for a breaking change, who is hit; for a compatible one, why nobody can complain.

**2. The proof.** For each breaking change, add a function to `CLIENTS`. It receives the library as a module and uses it as a real client would. It must

- pass with version 1.4;
- fail if only this one change is applied. It fails like real code does: with the error that the library or Python raises, or with an `assert` about its own result;
- pass if all changes *except* this one are applied. So each client stumbles over one thing only. A client that depends on something undocumented will fail here.

`uv run pytest --subject=work course/6-systems/api-evolution/gate` tries every client against all these versions.

Afterwards, answer for yourself: which of the breaking changes could be shipped in 1.5 after all, in another form? What would you do with the rest?
