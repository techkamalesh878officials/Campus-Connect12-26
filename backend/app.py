import os
from uuid import UUID

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client

load_dotenv()

supabase_url = os.environ.get("SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
if not supabase_url or not supabase_key:
    raise RuntimeError(
        "SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be configured."
    )

app = Flask(__name__)
supabase: Client = create_client(supabase_url, supabase_key)


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.route("/", methods=["GET"])
def index():
    return jsonify(
        {
            "service": "CampusConnect API",
            "endpoints": ["/api/events", "/api/events/<id>"],
        }
    )


@app.route("/api/events", methods=["GET"])
def list_events():
    try:
        limit = int(request.args.get("limit", "100"))
        offset = int(request.args.get("offset", "0"))
    except ValueError:
        return jsonify({"error": "limit and offset must be integers."}), 400

    if limit < 1 or limit > 100 or offset < 0:
        return jsonify(
            {"error": "limit must be 1-100 and offset must be non-negative."}
        ), 400

    try:
        response = (
            supabase.table("events")
            .select("id, title, capacity, status")
            .order("id")
            .range(offset, offset + limit - 1)
            .execute()
        )
    except APIError:
        app.logger.exception("Supabase query failed while listing events.")
        return jsonify({"error": "Event service unavailable."}), 502

    return jsonify(
        {"events": response.data, "limit": limit, "offset": offset}
    )


@app.route("/api/events/<event_id>", methods=["GET"])
def get_event(event_id):
    try:
        normalized_event_id = str(UUID(event_id))
    except ValueError:
        return jsonify({"error": "event id must be a valid UUID."}), 400

    try:
        response = (
            supabase.table("events")
            .select("id, title, capacity, status")
            .eq("id", normalized_event_id)
            .execute()
        )
    except APIError:
        app.logger.exception("Supabase query failed while loading an event.")
        return jsonify({"error": "Event service unavailable."}), 502

    if not response.data:
        return jsonify({"error": "Event not found."}), 404

    return jsonify({"event": response.data[0]})


if __name__ == "__main__":
    app.run(debug=False)
