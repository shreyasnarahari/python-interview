# Topic 11 — Medium Questions

### Q1: What is `typing.Protocol` and how does it differ from Abstract Base Classes (`abc.ABC`)?
**Answer**:
- `abc.ABC` uses **Nominal Subtyping**: Classes must explicitly inherit from the ABC (`class Sub(MyABC):`).
- `typing.Protocol` uses **Structural Subtyping** (static duck typing): Any class implementing matching methods automatically satisfies the Protocol without subclassing.
