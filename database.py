import os
import struct
import time
import logging
import pyodbc
from azure.identity import DefaultAzureCredential
from telemetry import track_sql_dependency

credential = DefaultAzureCredential()

MAX_CONNECTION_ATTEMPTS = 3
CONNECTION_TIMEOUT = 30
ELITE_SCORER_GOAL_THRESHOLD = 40

TRANSIENT_SQL_ERRORS = (
    "40613",
    "40197",
    "40501",
    "49918",
    "49919",
    "49920",
    "08001",
    "08S01",
    "HYT00",
    "HYT01"
)


def get_connection():
    server = os.getenv(
        "SQL_SERVER",
        "sql-final-nhl-dm.database.windows.net"
    )

    database = os.getenv(
        "SQL_DATABASE",
        "sqldb-final-nhl-dm"
    )

    connection_string = (
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server=tcp:{server},1433;"
        f"Database={database};"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
    )

    for attempt in range(1, MAX_CONNECTION_ATTEMPTS + 1):

        token = credential.get_token(
            "https://database.windows.net/.default"
        ).token

        token_bytes = token.encode("utf-16-le")

        token_struct = struct.pack(
            f"<I{len(token_bytes)}s",
            len(token_bytes),
            token_bytes
        )

        try:
            connection = pyodbc.connect(
                connection_string,
                attrs_before={1256: token_struct},
                timeout=CONNECTION_TIMEOUT
            )

            logging.info(
                "Azure SQL connection established on attempt %s.",
                attempt
            )

            return connection

        except pyodbc.Error as exc:
            error_message = str(exc)

            is_transient = any(
                error_code in error_message
                for error_code in TRANSIENT_SQL_ERRORS
            )

            if (
                not is_transient
                or attempt == MAX_CONNECTION_ATTEMPTS
            ):
                logging.error(
                    "Azure SQL connection failed on attempt %s.",
                    attempt
                )
                raise

            delay = 5 * (2 ** (attempt - 1))

            logging.warning(
                "Possible temporary Azure SQL connection failure. "
                "Attempt %s of %s. Retrying in %s seconds.",
                attempt,
                MAX_CONNECTION_ATTEMPTS,
                delay
            )

            time.sleep(delay)


@track_sql_dependency("SELECT Players")
def get_all_players():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, name, team, position,
                   jersey_number, goals, assists,
                   is_elite_scorer
            FROM dbo.Players
            ORDER BY id
        """)

        columns = [column[0] for column in cursor.description]

        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()


@track_sql_dependency("INSERT Player")
def insert_player(player):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO dbo.Players
                (name, team, position,
                 jersey_number, goals, assists)
            OUTPUT INSERTED.id,
                   INSERTED.name,
                   INSERTED.team,
                   INSERTED.position,
                   INSERTED.jersey_number,
                   INSERTED.goals,
                   INSERTED.assists,
                   INSERTED.is_elite_scorer
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            player["name"],
            player["team"],
            player["position"],
            player["jersey_number"],
            player["goals"],
            player["assists"]
        ))

        columns = [column[0] for column in cursor.description]
        row = cursor.fetchone()

        created_player = dict(zip(columns, row))

        connection.commit()

        return created_player

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@track_sql_dependency("UPDATE Player")
def update_player_in_db(player_id, updated_data):
    allowed_fields = [
        "name", "team", "position",
        "jersey_number", "goals", "assists"
    ]

    fields = [
        field for field in allowed_fields
        if field in updated_data
    ]

    connection = get_connection()

    try:
        cursor = connection.cursor()

        if fields:
            assignments = ", ".join(
                f"{field} = ?" for field in fields
            )

            values = [
                updated_data[field] for field in fields
            ]

            values.append(player_id)

            cursor.execute(f"""
                UPDATE dbo.Players
                SET {assignments}
                OUTPUT INSERTED.id,
                       INSERTED.name,
                       INSERTED.team,
                       INSERTED.position,
                       INSERTED.jersey_number,
                       INSERTED.goals,
                       INSERTED.assists,
                       INSERTED.is_elite_scorer
                WHERE id = ?
            """, values)

        else:
            cursor.execute("""
                SELECT id, name, team, position,
                       jersey_number, goals, assists,
                       is_elite_scorer
                FROM dbo.Players
                WHERE id = ?
            """, player_id)

        columns = [column[0] for column in cursor.description]
        row = cursor.fetchone()

        updated_player = (
            dict(zip(columns, row))
            if row is not None
            else None
        )

        connection.commit()

        return updated_player

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@track_sql_dependency("DELETE Player")
def delete_player_from_db(player_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM dbo.Players
            OUTPUT DELETED.id,
                   DELETED.name,
                   DELETED.team,
                   DELETED.position,
                   DELETED.jersey_number,
                   DELETED.goals,
                   DELETED.assists,
                   DELETED.is_elite_scorer
            WHERE id = ?
        """, player_id)

        columns = [column[0] for column in cursor.description]
        row = cursor.fetchone()

        deleted_player = (
            dict(zip(columns, row))
            if row is not None
            else None
        )

        connection.commit()

        return deleted_player

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@track_sql_dependency("UPDATE Batch Player Validation")
def validate_players_in_db():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE dbo.Players
            SET is_elite_scorer =
                CASE
                    WHEN goals >= ? THEN 1
                    ELSE 0
                END
            OUTPUT INSERTED.id
            WHERE is_elite_scorer <>
                CASE
                    WHEN goals >= ? THEN 1
                    ELSE 0
                END
        """, (
            ELITE_SCORER_GOAL_THRESHOLD,
            ELITE_SCORER_GOAL_THRESHOLD
        ))

        updated_count = len(cursor.fetchall())

        connection.commit()

        logging.info(
            "Batch player validation completed. "
            "Updated records: %s. Goal threshold: %s.",
            updated_count,
            ELITE_SCORER_GOAL_THRESHOLD
        )

        return updated_count

    except Exception:
        connection.rollback()

        logging.exception(
            "Batch player validation failed."
        )

        raise

    finally:
        connection.close()