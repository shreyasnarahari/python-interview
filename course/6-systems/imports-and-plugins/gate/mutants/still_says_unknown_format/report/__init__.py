"""Turn a file with "name,amount" lines into a report."""

from report.formats import FORMATS
from report.table import read, render

__all__ = ["FORMATS", "__version__", "read", "render"]
__version__ = "2.4.0"
