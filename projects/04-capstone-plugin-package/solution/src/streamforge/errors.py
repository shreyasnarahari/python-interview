class StreamForgeError(Exception):
    """Base class for expected streamforge failures."""


class DiscoveryError(StreamForgeError):
    def __init__(self, spec: str, stage: str, reason: str) -> None:
        super().__init__(f"plugin spec {spec!r} failed at stage {stage!r}: {reason}")
        self.spec = spec
        self.stage = stage


class TransformError(StreamForgeError):
    stage = "transform"

    def __init__(self, plugin_name: str, record_index: int) -> None:
        super().__init__(
            f"plugin {plugin_name!r} failed at stage {self.stage!r} "
            f"for record index {record_index}"
        )
        self.plugin_name = plugin_name
        self.record_index = record_index
