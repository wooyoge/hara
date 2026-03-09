"""Test script to check health and sleep data structure."""

import asyncio
from datetime import date, timedelta
from hara.providers.garmin import GarminProvider
import json


async def main():
    provider = GarminProvider()

    if not provider.client:
        print("❌ Not authenticated. Run 'hara connect garmin' first.")
        return

    print("=== Testing Health & Sleep Data ===\n")

    # Test last 3 days
    for i in range(3):
        test_date = date.today() - timedelta(days=i)
        print(f"\n{'='*60}")
        print(f"Date: {test_date}")
        print('='*60)

        # Test health stats
        print("\n1. Health Stats (get_stats):")
        try:
            stats = provider.client.get_stats(test_date.isoformat())
            print(f"  restingHeartRate: {stats.get('restingHeartRate')}")
            print(f"  hrvValue: {stats.get('hrvValue')}")
            print(f"  averageStressLevel: {stats.get('averageStressLevel')}")

            # Check for HRV in other possible locations
            print("\n  Searching for HRV data in response:")
            hrv_keys = [k for k in stats.keys() if 'hrv' in k.lower() or 'variability' in k.lower()]
            if hrv_keys:
                print(f"  Found HRV-related keys: {hrv_keys}")
                for key in hrv_keys:
                    print(f"    {key}: {stats.get(key)}")
            else:
                print("  No HRV-related keys found")

        except Exception as e:
            print(f"  Error: {e}")

        # Test sleep data
        print("\n2. Sleep Data (get_sleep_data):")
        try:
            sleep = provider.client.get_sleep_data(test_date.isoformat())
            print(f"  Type: {type(sleep)}")

            if isinstance(sleep, dict):
                print(f"  sleepTimeSeconds: {sleep.get('sleepTimeSeconds')}")
                print(f"  deepSleepSeconds: {sleep.get('deepSleepSeconds')}")
                print(f"  lightSleepSeconds: {sleep.get('lightSleepSeconds')}")
                print(f"  remSleepSeconds: {sleep.get('remSleepSeconds')}")
                print(f"  awakeSleepSeconds: {sleep.get('awakeSleepSeconds')}")

                # Check sleep scores
                sleep_scores = sleep.get('sleepScores', {})
                print(f"\n  Sleep Scores:")
                print(f"    overall: {sleep_scores.get('overall', {})}")
                print(f"    quality: {sleep_scores.get('quality', {})}")

                # Print all top-level keys
                print(f"\n  All available keys: {list(sleep.keys())[:20]}")
            else:
                print(f"  Unexpected type: {sleep}")

        except Exception as e:
            print(f"  Error: {e}")
            import traceback
            traceback.print_exc()

        # Test HRV data specifically
        print("\n3. HRV Data (get_hrv_data):")
        try:
            hrv = provider.client.get_hrv_data(test_date.isoformat())
            print(f"  HRV response: {json.dumps(hrv, indent=2, default=str)[:500]}")
        except Exception as e:
            print(f"  Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
