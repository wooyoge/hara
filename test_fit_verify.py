"""Verify generated FIT file can be parsed."""

from garmin_fit_sdk import Decoder, Stream

fit_file = "/tmp/test_workout.fit"

try:
    stream = Stream.from_file(fit_file)
    decoder = Decoder(stream)
    messages, errors = decoder.read()

    print(f"✅ FIT file parsed successfully")
    print(f"   Messages: {len(messages)}")
    print(f"   Errors: {len(errors)}")

    for msg_type, msg_data in messages.items():
        print(f"\n{msg_type}: {len(msg_data)} records")
        if msg_data:
            print(f"   Sample: {msg_data[0]}")

except Exception as e:
    print(f"❌ Failed to parse: {e}")
