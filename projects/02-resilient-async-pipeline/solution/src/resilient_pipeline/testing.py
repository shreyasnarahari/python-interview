import asyncio
from collections import defaultdict
from collections.abc import Mapping

from resilient_pipeline.pipeline import TransientError


class FakeTransport:
    def __init__(
        self,
        responses: Mapping[int, str],
        *,
        transient_failures: Mapping[int, int] | None = None,
        gates: Mapping[int, asyncio.Event] | None = None,
        delay: float = 0,
    ) -> None:
        self.responses = dict(responses)
        self.transient_failures = dict(transient_failures or {})
        self.gates = dict(gates or {})
        self.delay = delay
        self.calls: defaultdict[int, int] = defaultdict(int)
        self.called = asyncio.Event()

    async def fetch(self, record_id: int) -> str:
        self.calls[record_id] += 1
        self.called.set()
        if gate := self.gates.get(record_id):
            await gate.wait()
        if self.delay:
            await asyncio.sleep(self.delay)
        failures = self.transient_failures.get(record_id, 0)
        if failures > 0:
            self.transient_failures[record_id] = failures - 1
            raise TransientError(f"transient failure for record {record_id}")
        return self.responses[record_id]
