# Gate: a key for any JSON document

A service receives JSON documents and must notice when it has seen one before. A dict could do that at once, but the documents are dicts and lists, and those cannot be keys.

Write `freeze(document)`, which turns a document into something that can be a key, and `thaw(key)`, which turns it back.

What must hold:

1. **Same document, equal keys.** The order of the names in an object means nothing in JSON; the order in an array does. The numbers `1` and `1.0` are the same.
2. **Different documents, different keys.** JSON distinguishes `true` and `1`, `false` and `0`, `null` and `"null"`, `[]` and `{}`, `1` and `"1"`, `[1, [2]]` and `[[1], 2]`, and an object from an array that lists its names and values.
3. Every key can be hashed, and equal keys have equal hashes.
4. A key does not depend on the document any more. When the document changes afterwards, the key does not.
5. `thaw(freeze(document))` is the same document, made of new dicts and lists. The order of the names may differ.
6. Whatever is not JSON is refused. `TypeError` for other types, such as tuples, sets, bytes and objects, and for names that are not texts. `ValueError` for `nan` and the infinities. That holds at every depth.

The contract compares your keys for thousands of random pairs of documents with a slow method that is obviously right.

Before you write code, collect three pairs of different documents that a simple idea such as `str(document)`, `json.dumps(document)` or "make tuples out of everything" would confuse.
