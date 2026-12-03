import azure.functions as func
import logging
import json
import functools
import os
import hmac

from datetime import datetime, timezone

from telemetry import (
    initialize_telemetry,
    request_trace_context,
    record_validation_event
)

from database import (
    get_all_players,
    insert_player,
    update_player_in_db,
    delete_player_from_db,
    validate_players_in_db
)

initialize_telemetry()

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


class AuthError(Exception):
    pass


def handle_exceptions(handler):
    @functools.wraps(handler)
    def wrapper(*args, **kwargs):
        function_context = kwargs.get("context")

        with request_trace_context(function_context):
            try:
                return handler(*args, **kwargs)
            except AuthError as exc:
                return func.HttpResponse(
                    json.dumps({"error": str(exc)}),
                    status_code=401,
                    mimetype="application/json"
                )
            except Exception:
                logging.exception("Unhandled API exception")
                return func.HttpResponse(
                    json.dumps({"error": "Internal Server Error"}),
                    status_code=500,
                    mimetype="application/json"
                )

    return wrapper


def validate_token(req: func.HttpRequest):
    token = os.getenv("API_KEY")
    supplied_token = req.headers.get("x-api-key")

    if not token or token.strip().lower().startswith(
        "@microsoft.keyvault("
    ):
        logging.error(
            "API authentication configuration is unavailable."
        )
        raise AuthError("Unauthorized")

    if not supplied_token or not hmac.compare_digest(
        supplied_token.encode("utf-8"),
        token.encode("utf-8")
    ):
        logging.warning("Unauthorized API request rejected.")
        raise AuthError("Unauthorized")

    return token


@app.route(route="players", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
@handle_exceptions
def get_players(
    req: func.HttpRequest,
    context: func.Context
) -> func.HttpResponse:
    validate_token(req)

    logging.info("Retrieving all NHL players from Azure SQL.")

    stored_players = get_all_players()

    return func.HttpResponse(
        json.dumps(stored_players),
        status_code=200,
        mimetype="application/json"
    )


@app.route(route="players", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
@handle_exceptions
def create_player(
    req: func.HttpRequest,
    context: func.Context
) -> func.HttpResponse:
    validate_token(req)

    logging.info("Creating a new NHL player in Azure SQL.")

    try:
        player = req.get_json()
    except ValueError:
        return func.HttpResponse(
            json.dumps({"error": "Invalid JSON"}),
            status_code=400,
            mimetype="application/json"
        )

    required_fields = [
        "name", "team", "position",
        "jersey_number", "goals", "assists"
    ]

    if not isinstance(player, dict) or any(
        field not in player for field in required_fields
    ):
        return func.HttpResponse(
            json.dumps({"error": "Missing required player information"}),
            status_code=400,
            mimetype="application/json"
        )

    text_limits = {
        "name": 100,
        "team": 100,
        "position": 50
    }

    if (
        any(
            not isinstance(player[field], str)
            or not player[field].strip()
            or len(player[field].encode("utf-16-le")) // 2 > limit
            for field, limit in text_limits.items()
        )
        or any(
            type(player[field]) is not int
            or player[field] < 0
            or player[field] > 2147483647
            for field in ["jersey_number", "goals", "assists"]
        )
    ):
        return func.HttpResponse(
            json.dumps({"error": "Invalid player information"}),
            status_code=400,
            mimetype="application/json"
        )

    created_player = insert_player(player)

    return func.HttpResponse(
        json.dumps(created_player),
        status_code=201,
        mimetype="application/json"
    )


@app.route(route="players/{id}", methods=["PUT"], auth_level=func.AuthLevel.ANONYMOUS)
@handle_exceptions
def update_player(
    req: func.HttpRequest,
    context: func.Context
) -> func.HttpResponse:
    validate_token(req)

    logging.info("Updating an NHL player in Azure SQL.")

    try:
        player_id = int(req.route_params.get("id"))

        if player_id < 1 or player_id > 2147483647:
            raise ValueError("Invalid player ID")

    except (ValueError, TypeError):
        return func.HttpResponse(
            json.dumps({"error": "Invalid player ID"}),
            status_code=400,
            mimetype="application/json"
        )

    try:
        updated_data = req.get_json()
    except ValueError:
        return func.HttpResponse(
            json.dumps({"error": "Invalid JSON"}),
            status_code=400,
            mimetype="application/json"
        )

    if not isinstance(updated_data, dict):
        return func.HttpResponse(
            json.dumps({"error": "Invalid player information"}),
            status_code=400,
            mimetype="application/json"
        )

    text_limits = {
        "name": 100,
        "team": 100,
        "position": 50
    }

    if (
        any(
            not isinstance(updated_data[field], str)
            or not updated_data[field].strip()
            or len(updated_data[field].encode("utf-16-le")) // 2 > limit
            for field, limit in text_limits.items()
            if field in updated_data
        )
        or any(
            type(updated_data[field]) is not int
            or updated_data[field] < 0
            or updated_data[field] > 2147483647
            for field in ["jersey_number", "goals", "assists"]
            if field in updated_data
        )
    ):
        return func.HttpResponse(
            json.dumps({"error": "Invalid player information"}),
            status_code=400,
            mimetype="application/json"
        )

    updated_player = update_player_in_db(
        player_id,
        updated_data
    )

    if updated_player is None:
        return func.HttpResponse(
            json.dumps({"error": "Player not found"}),
            status_code=404,
            mimetype="application/json"
        )

    return func.HttpResponse(
        json.dumps(updated_player),
        status_code=200,
        mimetype="application/json"
    )


@app.route(route="players/{id}", methods=["DELETE"], auth_level=func.AuthLevel.ANONYMOUS)
@handle_exceptions
def delete_player(
    req: func.HttpRequest,
    context: func.Context
) -> func.HttpResponse:
    validate_token(req)

    logging.info("Deleting an NHL player from Azure SQL.")

    try:
        player_id = int(req.route_params.get("id"))

        if player_id < 1 or player_id > 2147483647:
            raise ValueError("Invalid player ID")

    except (ValueError, TypeError):
        return func.HttpResponse(
            json.dumps({"error": "Invalid player ID"}),
            status_code=400,
            mimetype="application/json"
        )

    deleted_player = delete_player_from_db(player_id)

    if deleted_player is None:
        return func.HttpResponse(
            json.dumps({"error": "Player not found"}),
            status_code=404,
            mimetype="application/json"
        )

    return func.HttpResponse(
        json.dumps({
            "message": "Player deleted successfully",
            "player": deleted_player
        }),
        status_code=200,
        mimetype="application/json"
    )


@app.route(route="players/validate", methods=["PATCH"], auth_level=func.AuthLevel.ANONYMOUS)
@handle_exceptions
def validate_players(
    req: func.HttpRequest,
    context: func.Context
) -> func.HttpResponse:
    validate_token(req)

    logging.info("Batch NHL player validation triggered.")

    updated_count = validate_players_in_db()

    timestamp = datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")

    logging.info(
        "Batch NHL player validation succeeded. "
        "Updated count: %s. Timestamp: %s.",
        updated_count,
        timestamp
    )

    record_validation_event(
        updated_count,
        timestamp
    )

    return func.HttpResponse(
        json.dumps({
            "updatedCount": updated_count,
            "timestamp": timestamp
        }),
        status_code=200,
        mimetype="application/json"
    )