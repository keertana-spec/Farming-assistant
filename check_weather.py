import sys
import pprint

# Ensure we can import from the services directory
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from services.weather_service import get_full_weather_report, get_weather

def main():
    # Ensure console can print tamil/emoji characters on windows BEFORE printing anything
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    print("======================================================")
    print("     🌾 AI Farming Assistant: Weather Checker 🌾")
    print("======================================================")
    print("Type a location to get the Agri-weather report.")
    print("Examples: Chennai, Coimbatore, Madurai, Thanjavur, Ooty")
    print("Type 'q' or 'quit' to exit.")
    
    while True:
        try:
            print("\n" + "-"*54)
            location = input("Enter location: ").strip()
            
            if location.lower() in ('q', 'quit', 'exit'):
                print("Exiting...")
                break
                
            if not location:
                continue
                
            print(f"\nFetching weather for '{location}'...\n")
            
            # Print the beautiful formatted Tamil summary 
            summary = get_weather(location)
            print(summary)
            
            # Give the option to see the raw JSON structured data
            show_raw = input("\nSee raw JSON dictionary data? (y/n): ").strip().lower()
            if show_raw == 'y':
                print("\n[ Raw JSON Data ]:")
                raw_data = get_full_weather_report(location)
                pprint.pprint(raw_data)
                
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"\nError fetching weather: {e}")

if __name__ == "__main__":
    main()
