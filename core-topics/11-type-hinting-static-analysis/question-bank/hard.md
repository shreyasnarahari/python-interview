# Topic 11 — Hard Questions

### Q1: Explain Variance in Python Type Systems (`Covariant`, `Contravariant`, `Invariant`).
**Answer**:
Given `Sub` as a subtype of `Super`:
- **Covariant** (`TypeVar('T_co', covariant=True)`): `Container[Sub]` is a subtype of `Container[Super]`. Used for read-only return types.
- **Contravariant** (`TypeVar('T_contra', contravariant=True)`): `Consumer[Super]` is a subtype of `Consumer[Sub]`. Used for write-only argument types.
- **Invariant** (Default `TypeVar('T')`): `List[Sub]` is NOT a subtype of `List[Super]` because mutating `List[Super]` by adding `Super` elements would break type safety for `List[Sub]`.
