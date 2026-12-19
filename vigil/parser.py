from vigil.errors import FlowValidationError
from vigil.units import duration_seconds
from vigil.validation import validate_flow


def parse_flow(row: list[str], mapping: dict[str, int], unit: str) -> dict:
    if len(row) <= max(mapping.values()):
        raise FlowValidationError(
            "MISSING_REQUIRED_COLUMNS", "Flow row is missing required columns"
        )

    duration_text = row[mapping["duration_s"]].strip()
    forward_text = row[mapping["fwd_packets"]].strip()
    backward_text = row[mapping["bwd_packets"]].strip()
    if not duration_text or not forward_text or not backward_text:
        raise FlowValidationError("MISSING_REQUIRED_VALUE")

    try:
        duration = float(duration_text)
    except ValueError:
        raise FlowValidationError("INVALID_DURATION") from None

    try:
        fwd_packets = int(forward_text)
        bwd_packets = int(backward_text)
    except ValueError:
        raise FlowValidationError("INVALID_PACKET_COUNT") from None

    duration_s = duration_seconds(duration, unit)
    validate_flow(duration_s, fwd_packets, bwd_packets)
    return {
        "duration_s": duration_s,
        "fwd_packets": fwd_packets,
        "bwd_packets": bwd_packets,
    }
