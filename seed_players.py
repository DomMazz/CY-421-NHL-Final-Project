
import json
import urllib.request
import urllib.error
from pathlib import Path

API_URL = "http://localhost:7071/api/players"

SETTINGS_FILE = Path(__file__).resolve().parent / "local.settings.json"

PLAYERS = [
    {
        "name": "Connor McDavid",
        "team": "Edmonton Oilers",
        "position": "Center",
        "jersey_number": 97,
        "goals": 64,
        "assists": 89
    },
    {
        "name": "Auston Matthews",
        "team": "Toronto Maple Leafs",
        "position": "Center",
        "jersey_number": 34,
        "goals": 69,
        "assists": 38
    },
    {
        "name": "Leon Draisaitl",
        "team": "Edmonton Oilers",
        "position": "Center",
        "jersey_number": 29,
        "goals": 41,
        "assists": 65
    },
    {
        "name": "Nathan MacKinnon",
        "team": "Colorado Avalanche",
        "position": "Center",
        "jersey_number": 29,
        "goals": 51,
        "assists": 89
    },
    {
        "name": "David Pastrnak",
        "team": "Boston Bruins",
        "position": "Right Wing",
        "jersey_number": 88,
        "goals": 47,
        "assists": 63
    },
    {
        "name": "Nikita Kucherov",
        "team": "Tampa Bay Lightning",
        "position": "Right Wing",
        "jersey_number": 86,
        "goals": 44,
        "assists": 100
    },
    {
        "name": "Sidney Crosby",
        "team": "Pittsburgh Penguins",
        "position": "Center",
        "jersey_number": 87,
        "goals": 42,
        "assists": 52
    },
    {
        "name": "Artemi Panarin",
        "team": "New York Rangers",
        "position": "Left Wing",
        "jersey_number": 10,
        "goals": 49,
        "assists": 71
    },
    {
        "name": "Kirill Kaprizov",
        "team": "Minnesota Wild",
        "position": "Left Wing",
        "jersey_number": 97,
        "goals": 40,
        "assists": 50
    },
    {
        "name": "Jack Hughes",
        "team": "New Jersey Devils",
        "position": "Center",
        "jersey_number": 86,
        "goals": 27,
        "assists": 47
    },
    {
        "name": "Cale Makar",
        "team": "Colorado Avalanche",
        "position": "Defenseman",
        "jersey_number": 8,
        "goals": 21,
        "assists": 69
    },
    {
        "name": "Quinn Hughes",
        "team": "Vancouver Canucks",
        "position": "Defenseman",
        "jersey_number": 43,
        "goals": 17,
        "assists": 75
    },
    {
        "name": "Victor Hedman",
        "team": "Tampa Bay Lightning",
        "position": "Defenseman",
        "jersey_number": 77,
        "goals": 13,
        "assists": 63
    },
    {
        "name": "Mitch Marner",
        "team": "Toronto Maple Leafs",
        "position": "Right Wing",
        "jersey_number": 16,
        "goals": 26,
        "assists": 59
    },
    {
        "name": "Brady Tkachuk",
        "team": "Ottawa Senators",
        "position": "Left Wing",
        "jersey_number": 7,
        "goals": 39,
        "assists": 37
    }
]


def load_api_key():
    with SETTINGS_FILE.open("r", encoding="utf-8-sig") as file:
        settings = json.load(file)

    api_key = settings.get("Values", {}).get("API_KEY")

    if not isinstance(api_key, str) or not api_key.strip():
        raise RuntimeError(
            "API_KEY is missing from local.settings.json."
        )

    return api_key


def send_request(method, api_key, player=None):
    data = None

    if player is not None:
        data = json.dumps(player).encode("utf-8")

    request = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            "x-api-key": api_key,
            "Content-Type": "application/json"
        },
        method=method
    )

    with urllib.request.urlopen(
        request,
        timeout=150
    ) as response:
        response_data = json.loads(
            response.read().decode("utf-8")
        )

        return response.status, response_data


def main():
    print("NHL Player Management API - Seed Script")
    print("-" * 50)

    try:
        api_key = load_api_key()

        status, existing_players = send_request(
            "GET",
            api_key
        )

        if status != 200 or not isinstance(existing_players, list):
            raise RuntimeError(
                "Unable to retrieve existing players."
            )

    except Exception as exc:
        print(
            f"Unable to initialize seed script: "
            f"{type(exc).__name__}"
        )
        return 1

    existing_names = {
        player["name"].strip().casefold()
        for player in existing_players
    }

    inserted_count = 0
    skipped_count = 0
    failed_count = 0

    for player in PLAYERS:
        player_name = player["name"]
        normalized_name = player_name.strip().casefold()

        if normalized_name in existing_names:
            print(f"SKIPPED: {player_name} already exists.")
            skipped_count += 1
            continue

        try:
            status, created_player = send_request(
                "POST",
                api_key,
                player
            )

            if status == 201:
                print(
                    f"CREATED: {player_name} "
                    f"(ID: {created_player['id']})"
                )

                existing_names.add(normalized_name)
                inserted_count += 1

            else:
                print(
                    f"FAILED: {player_name} "
                    f"(HTTP {status})"
                )
                failed_count += 1

        except urllib.error.HTTPError as exc:
            print(
                f"FAILED: {player_name} "
                f"(HTTP {exc.code})"
            )
            failed_count += 1

        except Exception as exc:
            print(
                f"FAILED: {player_name} "
                f"({type(exc).__name__})"
            )
            failed_count += 1

    print("-" * 50)
    print("Seed operation completed.")
    print(f"Players inserted: {inserted_count}")
    print(f"Players skipped:  {skipped_count}")
    print(f"Players failed:   {failed_count}")
    print("-" * 50)

    return 1 if failed_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
