"""Resilient asynchronous record ingestion."""

from resilient_pipeline.pipeline import Pipeline, PipelineError, TransientError

__version__ = "1.0.0"
__all__ = ["Pipeline", "PipelineError", "TransientError", "__version__"]
