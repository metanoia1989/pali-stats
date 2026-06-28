"""CLI to import existing text data into SQLite."""

import asyncio
import glob
from pathlib import Path

from app.database import init_db, import_usage, import_traffic
from app.parser import parse_usage, parse_traffic


def import_all() -> None:
    """Scan data/ directory and import all text files."""
    asyncio.run(_import_all())


async def _import_all() -> None:
    await init_db()
    data_dir = Path(__file__).resolve().parent.parent / "data"

    # Import usage files
    usage_files = sorted(glob.glob(str(data_dir / "pali_usage_*.txt")))
    usage_rows = []
    for fp in usage_files:
        fname = Path(fp).name
        text = Path(fp).read_text(encoding="utf-8", errors="replace")
        parsed = parse_usage(text, filename=fname)
        usage_rows.append(parsed)

    n_usage = await import_usage(usage_rows)
    print(f"  usage: {n_usage} new snapshots from {len(usage_files)} files")

    # Import traffic files
    traffic_files = sorted(glob.glob(str(data_dir / "pali_traffic_*.txt")))
    traffic_rows = []
    for fp in traffic_files:
        fname = Path(fp).name
        text = Path(fp).read_text(encoding="utf-8", errors="replace")
        parsed = parse_traffic(text, filename=fname)
        traffic_rows.append(parsed)

    n_traffic = await import_traffic(traffic_rows)
    print(f"  traffic: {n_traffic} new snapshots from {len(traffic_files)} files")


if __name__ == "__main__":
    import_all()
