"""FIT workout file writer - minimal implementation."""

import struct
from pathlib import Path
from datetime import datetime
from hara.models import DailyWorkout, WorkoutStep

FIT_EPOCH = datetime(1989, 12, 31, 0, 0, 0)


def _calc_crc(data: bytes) -> int:
    """Calculate CRC for FIT file."""
    crc = 0
    for byte in data:
        for _ in range(8):
            if (crc & 1) != (byte & 1):
                crc = ((crc >> 1) ^ 0xA001) & 0xFFFF
            else:
                crc = (crc >> 1) & 0xFFFF
            byte >>= 1
    return crc


def write_fit_workout(workout: DailyWorkout, output_path: Path) -> bool:
    """Write DailyWorkout to FIT workout file."""
    try:
        data = bytearray()

        # File header (14 bytes)
        header_size = 14
        protocol_version = 0x20
        profile_version = 2132
        data_size = 0  # Will update later
        data_type = b'.FIT'

        header = struct.pack('<BBHI4s', header_size, protocol_version, profile_version, data_size, data_type)
        header += struct.pack('<H', _calc_crc(header[:12]))

        # Definition message for file_id (message 0)
        data.append(0x40)  # Definition message, local message 0
        data.append(0x00)  # Reserved
        data.append(0x00)  # Architecture (little endian)
        data += struct.pack('<H', 0)  # Global message number (file_id)
        data.append(4)  # Number of fields

        # Fields: type, manufacturer, product, time_created
        data += bytes([0, 1, 0])  # field 0: type (enum)
        data += bytes([1, 2, 132])  # field 1: manufacturer (uint16)
        data += bytes([2, 2, 132])  # field 2: product (uint16)
        data += bytes([4, 4, 134])  # field 4: time_created (uint32)

        # Data message for file_id
        data.append(0x00)  # Data message, local message 0
        data.append(4)  # type = workout
        data += struct.pack('<H', 255)  # manufacturer = development
        data += struct.pack('<H', 0)  # product
        timestamp = int((datetime.combine(workout.date, datetime.min.time()) - FIT_EPOCH).total_seconds())
        data += struct.pack('<I', timestamp)

        # Definition message for workout (message 26)
        data.append(0x41)  # Definition message, local message 1
        data.append(0x00)
        data.append(0x00)
        data += struct.pack('<H', 26)  # Global message number (workout)
        data.append(2)  # Number of fields

        data += bytes([4, 1, 0])  # field 4: sport (enum)
        data += bytes([6, 2, 132])  # field 6: num_valid_steps (uint16)

        # Data message for workout
        data.append(0x01)  # Data message, local message 1
        data.append(1)  # sport = running
        data += struct.pack('<H', len(workout.steps))

        # Definition message for workout_step (message 27)
        data.append(0x42)  # Definition message, local message 2
        data.append(0x00)
        data.append(0x00)
        data += struct.pack('<H', 27)  # Global message number (workout_step)
        data.append(4)  # Number of fields

        data += bytes([254, 2, 132])  # field 254: message_index (uint16)
        data += bytes([0, 1, 0])  # field 0: duration_type (enum)
        data += bytes([1, 4, 134])  # field 1: duration_value (uint32)
        data += bytes([3, 1, 0])  # field 3: intensity (enum)

        # Data messages for workout steps
        for idx, step in enumerate(workout.steps):
            data.append(0x02)  # Data message, local message 2
            data += struct.pack('<H', idx)
            data.append(0)  # duration_type = time
            data += struct.pack('<I', step.duration_seconds * 1000)  # milliseconds
            intensity_map = {'z1': 0, 'z2': 1, 'z3': 1, 'z4': 2, 'z5': 2}
            data.append(intensity_map.get(step.intensity_zone.value, 1))

        # Update data size in header
        data_size = len(data)
        header = struct.pack('<BBHI4s', header_size, protocol_version, profile_version, data_size, data_type)
        header += struct.pack('<H', _calc_crc(header[:12]))

        # Write file
        with open(output_path, 'wb') as f:
            f.write(header)
            f.write(data)
            f.write(struct.pack('<H', _calc_crc(data)))

        return True
    except Exception:
        return False
