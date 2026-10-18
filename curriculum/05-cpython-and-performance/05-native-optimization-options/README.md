# Native optimization options

## Prerequisites

- Memory views, byte strings, profiling, and benchmarking

## Outcomes

- Configure a small `ctypes` foreign-function interface with correct argument and return types.
- Explain where Python object semantics end and native-library semantics begin.
- Choose between algorithmic work, built-ins, native extensions, and existing native libraries using measurements.

## Mastery gate

Wrap a native function that accepts and returns non-trivial data. Test boundary and lifetime behavior, measure call overhead against a Python built-in, and defend whether the native boundary belongs inside or outside the hot loop.
