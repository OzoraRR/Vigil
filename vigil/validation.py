import math

from vigil.errors import FlowValidationError


def validate_flow(duration_s: float, fwd_packets: int, bwd_packets: int) -> None:

    if not math.isfinite(duration_s):
        raise FlowValidationError("NON_FINITE_DURATION", "Duration must be finite")

    if duration_s < 0:
        raise FlowValidationError("NEGATIVE_DURATION", "Duration cannot be negative")

    if type(fwd_packets) is not int:
        raise FlowValidationError(
            "INVALID_PACKET_COUNT", "Forward packets must be an integer"
        )

    if type(bwd_packets) is not int:
        raise FlowValidationError(
            "INVALID_PACKET_COUNT", "Backward packets must be an integer"
        )

    if fwd_packets < 0:
        raise FlowValidationError(
            "INVALID_PACKET_COUNT", "Forward packets cannot be negative"
        )

    if bwd_packets < 0:
        raise FlowValidationError(
            "INVALID_PACKET_COUNT", "Backward packets cannot be negative"
        )

    if fwd_packets == 0 and bwd_packets == 0:
        raise FlowValidationError(
            "NO_PACKETS", "At least one of forward or backward packets must be non-zero"
        )
