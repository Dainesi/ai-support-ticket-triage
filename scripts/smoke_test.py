"""Send a battery of tickets to a running server and print the statistics.

Usage:
    uvicorn src.main:app          # in another terminal, with GEMINI_API_KEY set
    python scripts/smoke_test.py [--base-url http://127.0.0.1:8000]
"""

import argparse

import httpx

TICKETS = [
    ("ana", "The main switch on the 2nd floor stopped answering ping and the whole finance department has no access to the ERP."),
    ("bruno", "A workstation beeps three long times on boot and shows no video on the monitor."),
    ("carla", "A new intern needs an Active Directory account and access to the shared folder."),
    ("diego", "The accounting software crashes every time I export the monthly report, but I can use the web version."),
    ("elisa", "How do I change the font size of my email signature?"),
    ("fabio", "The mail server is rejecting all incoming messages and we suspect a ransomware attack."),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Ticket triage smoke test")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    with httpx.Client(base_url=args.base_url, timeout=60.0) as client:
        for user, description in TICKETS:
            response = client.post("/tickets/triage", json={"user": user, "description": description})
            if response.status_code == 201:
                body = response.json()
                print(f"[{response.status_code}] {body['category']:<9} / {body['priority']:<8} <- {description[:60]}")
            else:
                print(f"[{response.status_code}] {response.text}")

        print("\nStatistics:")
        for row in client.get("/tickets/statistics").json():
            print(f"  {row['category']:<9} {row['priority']:<8} {row['total']}")


if __name__ == "__main__":
    main()
