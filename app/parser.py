"""Parse surge usage/traffic text output into structured data."""

import re
from datetime import datetime


def _parse_size(text: str) -> int:
    """Convert size string like '23.64 MB', '845.70 KB', '670.00 B' to bytes."""
    text = text.strip()
    m = re.match(r"([\d,.]+)\s*(B|KB|MB|GB|TB)\b", text, re.IGNORECASE)
    if not m:
        return 0
    val = float(m.group(1).replace(",", ""))
    unit = m.group(2).upper()
    return int(val * {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}[unit])


def _parse_count(text: str) -> int:
    """Convert '1.71k', '212', '2.3m' to int."""
    text = text.strip().replace(",", "")
    m = re.match(r"([\d.]+)([kmb]?)", text, re.IGNORECASE)
    if not m:
        return 0
    val = float(m.group(1))
    suffix = m.group(2).lower()
    return int(val * {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}.get(suffix, 1))


def _snapshot_at(filename: str) -> str:
    """Extract timestamp from filename like pali_usage_20260628_1546.txt."""
    m = re.search(r"(\d{8}_\d{4})", filename)
    if m:
        dt = datetime.strptime(m.group(1), "%Y%m%d_%H%M")
        return dt.isoformat()
    return datetime.now().isoformat()


def parse_usage(text: str, filename: str = "") -> dict:
    """Parse `surge usage <domain>` output.

    Returns:
        snapshot_at: ISO timestamp
        files: list of {file_path, yesterday_bytes, monthly_bytes}
        total_monthly: int (ESTIMATED MONTHLY BANDWIDTH)
    """
    result: dict = {
        "snapshot_at": _snapshot_at(filename) if filename else datetime.now().isoformat(),
        "files": [],
        "total_monthly": 0,
    }

    lines = text.strip().splitlines()
    in_table = False

    for line in lines:
        stripped = line.strip()

        # Detect total
        if "ESTIMATED MONTHLY BANDWIDTH" in stripped:
            m2 = re.match(r"([\d,.]+\s+(B|KB|MB|GB|TB))", stripped)
            if m2:
                result["total_monthly"] = _parse_size(m2.group(1))
            continue

        # Detect table header
        if re.match(r"YESTERDAY\s+MONTHLY\s+FILENAME", stripped):
            in_table = True
            continue

        # --- line (separator)
        if re.match(r"[-]+", stripped):
            continue

        # Parse table rows
        if in_table and stripped:
            # Format: " 23.64 MB  709.08 MB  /assets/audio/..."
            m = re.match(
                r"([\d,.]+\s+(?:B|KB|MB|GB|TB))\s+([\d,.]+\s+(?:B|KB|MB|GB|TB))\s+(/\S.*)",
                stripped,
                re.IGNORECASE,
            )
            if m:
                result["files"].append({
                    "file_path": m.group(3),
                    "yesterday_bytes": _parse_size(m.group(1)),
                    "monthly_bytes": _parse_size(m.group(2)),
                })

    return result


def parse_traffic(text: str, filename: str = "") -> dict:
    """Parse `surge traffic <domain>` output.

    Returns:
        snapshot_at: ISO timestamp
        total_visits: int
        total_uniques: int
        total_connections: int
        root_visits: int (visits to /)
        not_founds: list of {path, count}
    """
    result: dict = {
        "snapshot_at": _snapshot_at(filename) if filename else datetime.now().isoformat(),
        "total_visits": 0,
        "total_uniques": 0,
        "total_connections": 0,
        "root_visits": 0,
        "not_founds": [],
    }

    lines = text.strip().splitlines()
    in_visits = False
    in_notfound = False

    for line in lines:
        stripped = line.strip()

        # Summary line: Visits: 212  -62.5%
        m = re.match(r"Visits:\s+([\d.,kKmMgGbBtTa]+\w*)", stripped)
        if m and "VISITS:" not in stripped:
            result["total_visits"] = _parse_count(m.group(1))
            continue

        m = re.match(r"Uniques:\s+([\d.,kKmMgGbBtTa]+\w*)", stripped)
        if m:
            result["total_uniques"] = _parse_count(m.group(1))
            continue

        m = re.match(r"Connections:\s+([\d.,kKmMgGbBtTa]+\w*)", stripped)
        if m:
            result["total_connections"] = _parse_count(m.group(1))
            continue

        # Section headers
        if re.match(r"VISITS:\s+yesterday", stripped):
            in_visits = True
            in_notfound = False
            continue

        if re.match(r"NOT FOUND:\s+yesterday", stripped):
            in_visits = False
            in_notfound = True
            continue

        # Visit rows: "      51  /"
        if in_visits:
            m = re.match(r"\s*(\d+)\s+(/\S*)\s*", stripped)
            if m:
                path = m.group(2)
                cnt = int(m.group(1))
                if path == "/":
                    result["root_visits"] = cnt
                break  # only need / path, stop after first matches

        # 404 rows
        if in_notfound:
            m = re.match(r"\s*(\d+)\s+(/\S*)\s*", stripped)
            if m:
                result["not_founds"].append({
                    "path": m.group(2),
                    "count": int(m.group(1)),
                })

    return result
