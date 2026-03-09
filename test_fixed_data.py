"""Test fixed health and sleep data fetching."""

import asyncio
from datetime import date, timedelta
from hara.providers.garmin import GarminProvider


async def main():
    provider = GarminProvider()

    if not provider.client:
        print("❌ Not authenticated. Run 'hara connect garmin' first.")
        return

    print("=== Testing Fixed Health & Sleep Data ===\n")

    # Test last 3 days
    for i in range(3):
        test_date = date.today() - timedelta(days=i)
        print(f"\nDate: {test_date}")
        print('-' * 60)

        # Test health stats
        health_stats = await provider.get_health_stats(test_date)
        if health_stats:
            print(f"✅ Health Stats:")
            print(f"   Resting HR: {health_stats.resting_hr}")
            print(f"   HRV: {health_stats.hrv}")
            print(f"   Stress Level: {health_stats.stress_level}")
        else:
            print("❌ No health stats")

        # Test sleep data
        sleep_data = await provider.get_sleep_data(test_date)
        if sleep_data:
            print(f"✅ Sleep Data:")
            print(f"   Duration: {sleep_data.duration_seconds // 3600}h {(sleep_data.duration_seconds % 3600) // 60}m")
            print(f"   Deep Sleep: {sleep_data.deep_sleep_seconds // 60}m")
            print(f"   Quality Score: {sleep_data.quality_score}")
        else:
            print("❌ No sleep data")


if __name__ == "__main__":
    asyncio.run(main())
