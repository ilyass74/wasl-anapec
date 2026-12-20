import sys

from prometheus_fastapi_instrumentator import Instrumentator

if sys.platform == "win32":
    import psutil
    from prometheus_client import Gauge

    process = psutil.Process()
    Gauge("process_resident_memory_bytes", "Mémoire résidente").set_function(
        lambda: process.memory_info().rss
    )


def install(app):
    Instrumentator(
        should_group_status_codes=False,
        should_ignore_untemplated=True,
        excluded_handlers=["/metrics", "/assets.*"],
    ).instrument(
        app,
        latency_lowr_buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
    ).expose(
        app, include_in_schema=False
    )
