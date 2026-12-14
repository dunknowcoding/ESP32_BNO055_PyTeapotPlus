"""Decode the paired field markers emitted by bno055_udp_miniC3."""
import math


def read_frame(source, serial_mode, quaternion):
    try:
        packet = source.readline() if serial_mode else source.recvfrom(1024)[0]
        fields = packet.decode("ascii").split()
        markers = "wabc" if quaternion else "ypr"
        if len(fields) != len(markers):
            return None
        values = []
        for field, marker in zip(fields, markers):
            if len(field) < 3 or field[0] != marker or field[-1] != marker:
                return None
            value = float(field[1:-1])
            if not math.isfinite(value):
                return None
            values.append(value)
    except (ValueError, TimeoutError):
        return None

    if quaternion:
        # The sender rounds each component to four decimal places.
        norm = math.hypot(*values)
        if not norm or not math.isfinite(norm):
            return None
        return [value / norm for value in values]
    return values
