# Real Interview Questions — Company Index & Directory

This directory contains real Python technical interview questions, gotchas, system design challenges, and CPython deep dives split into **individual company-wise guide files**.

---

## 🏢 Company Question Files Index

| Target Company | Focus Areas | Master Guide Link |
|---|---|---|
| 🌐 **Google** | CPython Internals, Stream Chunking, Thread-safe LRU Cache, Bytecode Lookups | [google.md](google.md) |
| ♾️ **Meta** | Memory Profiling (`tracemalloc`), Cyclic GC Inspection, Custom Typed Descriptors | [meta.md](meta.md) |
| 📦 **Amazon / AWS** | Atomic File Writer Context Manager, Vector2D Dunder Protocol, Top-K Frequent Words | [amazon.md](amazon.md) |
| 🪟 **Microsoft** | Structural Subtyping (`Protocol`), Custom `@retry` Decorator Factories | [microsoft.md](microsoft.md) |
| 🎬 **Netflix** | Structured Concurrency (`asyncio.TaskGroup`), Thread-Safe `SingletonMeta` Metaclasses | [netflix.md](netflix.md) |
| 🧱 **Databricks** | Sliding Window Median Heaps, Memory Footprint Optimization via `__slots__` | [databricks.md](databricks.md) |
| 🤖 **OpenAI / AI Labs** | Async LLM Token Streams with Backpressure, Runtime Schema Validation Decorators | [openai.md](openai.md) |
| 🚗 **Uber / Lyft** | Thread-safe Sliding Window Rate Limiters, Multi-core `ProcessPoolExecutor` IPC | [uber.md](uber.md) |
| ☁️ **Cloudflare / Edge** | Asynchronous Token Bucket Rate Limiters, Edge Socket Processing | [cloudflare.md](cloudflare.md) |
| ❄️ **Snowflake / Palantir** | Disassembling CPython VM Bytecode, Custom Serialization Protocols | [snowflake.md](snowflake.md) |
| 📈 **Citadel / Quant** | Zero-Copy `memoryview` Slicing, SPSC Lock-Free Queues, C-Extension `nogil` Blocks | [citadel-quant.md](citadel-quant.md) |

---

## 🎯 How to Use These Guides
Each company markdown file contains:
1. **Company Overview & Specific Interview Philosophy**.
2. **Detailed Technical Questions** with difficulty ratings (Intermediate, Hard).
3. **Deep CPython & Architectural Explanations**.
4. **Verified, Runnable Python Solutions** complete with inline assertion tests.
