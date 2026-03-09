"""Test script to check available Garmin data."""

import asyncio
from datetime import date, timedelta
from hara.providers.garmin import GarminProvider
import json


async def main():
    provider = GarminProvider()

    if not provider.client:
        print("❌ Not authenticated. Run 'hara connect garmin' first.")
        return

    print("=== Testing Garmin API Data ===\n")

    # Test 1: User profile/settings
    print("1. User Profile:")
    try:
        user_profile = provider.client.get_user_profile()
        print(json.dumps(user_profile, indent=2, default=str))
    except Exception as e:
        print(f"Error: {e}")

    print("\n" + "="*50 + "\n")

    # Test 2: Daily stats
    print("2. Daily Stats (today):")
    try:
        stats = provider.client.get_stats(date.today().isoformat())
        print(json.dumps(stats, indent=2, default=str))
    except Exception as e:
        print(f"Error: {e}")

    print("\n" + "="*50 + "\n")

    # Test 3: VO2 Max data
    print("3. VO2 Max:")
    try:
        vo2max = provider.client.get_max_metrics(date.today().isoformat())
        print(json.dumps(vo2max, indent=2, default=str))
    except Exception as e:
        print(f"Error: {e}")

    print("\n" + "="*50 + "\n")

    # Test 4: Heart rate data
    print("4. Heart Rate Data (today):")
    try:
        hr_data = provider.client.get_heart_rates(date.today().isoformat())
        print(json.dumps(hr_data, indent=2, default=str))
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
