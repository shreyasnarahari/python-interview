from collections.abc import Iterable

from resilient_pipeline.models import Record, Transport


async def ingest(transport: Transport, record_ids: Iterable[int]) -> list[Record]:
    """Implement bounded workers, retry, timeout, ordering, and structured shutdown."""
    raise NotImplementedError
