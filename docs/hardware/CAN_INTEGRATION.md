# CAN Integration

CAN support has a receive-only python-can adapter. Decoding requires a
user-supplied DBC and explicit signal mapping. No CAN ID, DBC, transmitter, or
vehicle signal definition is invented by the project.

## Configuration

- Interface/backend
- Channel
- Bitrate
- Optional receive mask/filter
- Explicit DBC or signal definition
- Timestamping source
- Decoder version

## Safety

- Default receive-only
- Reject transmit configuration
- Never send arbitrary frames
- Keep raw frame logging separate from decoded measurements
- Document every signal source and unit

python-can and cantools are optional extras. Software decoding can be tested
with injected bus and DBC objects; this does not verify a physical adapter,
vehicle, or signal mapping.
