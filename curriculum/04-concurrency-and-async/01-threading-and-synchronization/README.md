# Threading and synchronization

## Prerequisites

- Stage 1 mutability and Stage 3 testing

## Outcomes

- Force a lost-update interleaving deterministically with a barrier.
- Protect compound state transitions rather than assuming bytecode-level safety.
- Apply lock ownership and ordering to avoid deadlocks.

## Mastery gate

Repair two components that transfer state in opposite orders. Prove the original deadlock with controlled scheduling, then enforce one lock order and test both transfer directions.
