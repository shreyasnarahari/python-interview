from pathlib import Path

import streamforge


def test_public_api_and_typing_marker() -> None:
    assert streamforge.__version__ == "1.0.0"
    assert streamforge.__all__ == [
        "AsyncPipeline",
        "DiscoveryError",
        "Pipeline",
        "Plugin",
        "Record",
        "Result",
        "StreamForgeError",
        "TransformError",
        "__version__",
        "discover_plugins",
    ]
    assert all(hasattr(streamforge, name) for name in streamforge.__all__)
    assert streamforge.__file__ is not None
    assert Path(streamforge.__file__).with_name("py.typed").is_file()
