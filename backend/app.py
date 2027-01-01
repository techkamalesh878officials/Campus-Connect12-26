import os
import atexit
import signal
from uuid import UUID

# Existing Render API deployment.
# https://campus-connect12-26.onrender.com/
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client
from ephemeral import EphemeralStore

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")

LOCAL_EPHEMERAL = os.environ.get("LOCAL_EPHEMERAL", "0") == "1"
app = Flask(__name__)
instance_id = str(UUID(int=0))
store = None
supabase: Client | None = None
if LOCAL_EPHEMERAL:
    store = EphemeralStore()
    instance_id = store.instance_id
    _cleaned = False
    def _cleanup_ephemeral():
        global _cleaned
        if not _cleaned:
            store.cleanup()
            _cleaned = True
            print("CampusConnect ephemeral files cleaned up.", flush=True)
    atexit.register(_cleanup_ephemeral)
    def _cleanup_signal(signum, _frame):
        _cleanup_ephemeral()
        raise SystemExit(128 + signum)
    try:
        signal.signal(signal.SIGTERM, _cleanup_signal)
        signal.signal(signal.SIGINT, _cleanup_signal)
    except ValueError:
        pass
else:
    if not url or not key:
        raise RuntimeError("SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be configured.")
    supabase = create_client(url, key)


def _safe_body(value):
    if isinstance(value, dict):
        sensitive = {"password", "secret", "token", "key", "authorization", "service_role"}
        return {k: ("[REDACTED]" if k.lower() in sensitive or k.lower().endswith("_key") else _safe_body(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [_safe_body(item) for item in value]
    return value


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "http://localhost:5173" if LOCAL_EPHEMERAL else os.environ.get("FRONTEND_ORIGIN", "*")
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    if LOCAL_EPHEMERAL and store:
        try:
            store.log({"timestamp": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(), "server_instance_id": instance_id, "method": request.method, "path": request.path, "body": _safe_body(request.get_json(silent=True) or {}), "status": response.status_code, "summary": response.get_json(silent=True)})
        except OSError:
            app.logger.exception("Could not write ephemeral action log")
    return response


@app.before_request
def handle_options_preflight():
    if request.method == "OPTIONS":
        return "", 204


@app.teardown_appcontext
def close_ephemeral_connection(_error=None):
    # Each EphemeralStore operation closes its own short-lived SQLite connection.
    return None


@app.route("/", methods=["GET"])
def index():
    return jsonify({"service": "CampusConnect API", "endpoints": ["/api/events", "/api/me/registrations", "/api/registrations", "/api/events/<id>/registrations"]})


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "mode": "local_ephemeral" if LOCAL_EPHEMERAL else "production", "server_instance_id": instance_id})


@app.route("/api/<path:path>", methods=["OPTIONS"])
def preflight(path):
    return "", 204


def valid_uuid(value):
    try:
        return str(UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        return None


def body():
    return request.get_json(silent=True) or {}


def api_error(message, status=400):
    return jsonify({"error": message}), status


def db_failure(action):
    app.logger.exception("Supabase query failed: %s", action)
    return api_error("Event service unavailable.", 502)


@app.route("/api/users", methods=["GET"])
def list_users():
    role = request.args.get("role")
    if LOCAL_EPHEMERAL:
        return jsonify({"users": store.users(role)})
    query = supabase.table("users").select("id,email,role").order("email")
    if role in ("student", "organizer"):
        query = query.eq("role", role)
    try:
        return jsonify({"users": query.execute().data})
    except APIError:
        return db_failure("listing users")


@app.route("/api/events", methods=["GET", "POST"])
def events_collection():
    if request.method == "GET":
        try:
            limit, offset = int(request.args.get("limit", "100")), int(request.args.get("offset", "0"))
        except ValueError:
            return api_error("limit and offset must be integers.")
        if limit < 1 or limit > 100 or offset < 0:
            return api_error("limit must be 1-100 and offset must be non-negative.")
        organizer = valid_uuid(request.args.get("organizer_id")) if request.args.get("organizer_id") else None
        if request.args.get("organizer_id") and not organizer:
            return api_error("organizer_id must be a valid UUID.")
        if LOCAL_EPHEMERAL:
            return jsonify({"events": store.events(limit, offset, organizer), "limit": limit, "offset": offset})
        try:
            query = supabase.table("events").select("id,organizer_id,title,capacity,status").order("id").range(offset, offset + limit - 1)
            organizer = valid_uuid(request.args.get("organizer_id")) if request.args.get("organizer_id") else None
            if request.args.get("organizer_id") and not organizer:
                return api_error("organizer_id must be a valid UUID.")
            if organizer:
                query = query.eq("organizer_id", organizer)
            return jsonify({"events": query.execute().data, "limit": limit, "offset": offset})
        except APIError:
            return db_failure("listing events")

    data = body()
    organizer_id = valid_uuid(data.get("organizer_id"))
    title, capacity = data.get("title"), data.get("capacity")
    if not organizer_id or not isinstance(title, str) or not title.strip() or not isinstance(capacity, int) or capacity < 1:
        return api_error("organizer_id, a non-empty title, and positive integer capacity are required.")
    if LOCAL_EPHEMERAL:
        if not any(user["id"] == organizer_id for user in store.users("organizer")):
            return api_error("Organizer profile not found.", 403)
        return jsonify({"event": store.add_event(organizer_id, title, capacity)}), 201
    try:
        owner = supabase.table("users").select("id").eq("id", organizer_id).eq("role", "organizer").execute().data
        if not owner:
            return api_error("Organizer profile not found.", 403)
        response = supabase.table("events").insert({"organizer_id": organizer_id, "title": title.strip(), "capacity": capacity, "status": "open"}).execute()
        return jsonify({"event": response.data[0]}), 201
    except APIError:
        return db_failure("creating event")


@app.route("/api/events/<event_id>", methods=["GET", "PATCH", "DELETE"])
def event_item(event_id):
    event_id = valid_uuid(event_id)
    if not event_id:
        return api_error("event id must be a valid UUID.")
    if LOCAL_EPHEMERAL:
        data = body()
        if request.method == "GET":
            rows = [event for event in store.events(10000) if event["id"] == event_id]
            return (jsonify({"event": rows[0]}), 200) if rows else api_error("Event not found.", 404)
        organizer_id = valid_uuid(data.get("organizer_id"))
        if not organizer_id:
            return api_error("organizer_id must be a valid UUID.")
        if request.method == "DELETE":
            return (jsonify({"deleted": True}), 200) if store.delete_event(event_id, organizer_id) else api_error("Event not found for this organizer.", 404)
        changes = {}
        if "title" in data:
            if not isinstance(data["title"], str) or not data["title"].strip(): return api_error("title must not be empty.")
            changes["title"] = data["title"].strip()
        if "capacity" in data:
            if not isinstance(data["capacity"], int) or data["capacity"] < 1: return api_error("capacity must be a positive integer.")
            changes["capacity"] = data["capacity"]
        if "status" in data:
            if data["status"] not in ("open", "closed"): return api_error("status must be open or closed.")
            changes["status"] = data["status"]
        if not changes: return api_error("No event fields to update.")
        updated, reason = store.update_event(event_id, organizer_id, changes)
        if reason == "missing": return api_error("Event not found for this organizer.", 404)
        if reason == "capacity": return api_error("Capacity cannot be lower than current registrations.", 409)
        return jsonify({"event": updated})
    try:
        query = supabase.table("events").select("id,organizer_id,title,capacity,status").eq("id", event_id)
        if request.method == "GET":
            rows = query.execute().data
            return (jsonify({"event": rows[0]}), 200) if rows else api_error("Event not found.", 404)
        data = body()
        organizer_id = valid_uuid(data.get("organizer_id"))
        if not organizer_id:
            return api_error("organizer_id must be a valid UUID.")
        rows = query.eq("organizer_id", organizer_id).execute().data
        if not rows:
            return api_error("Event not found for this organizer.", 404)
        if request.method == "DELETE":
            supabase.table("registrations").delete().eq("event_id", event_id).execute()
            supabase.table("events").delete().eq("id", event_id).eq("organizer_id", organizer_id).execute()
            return jsonify({"deleted": True})
        changes = {}
        if "title" in data:
            if not isinstance(data["title"], str) or not data["title"].strip():
                return api_error("title must not be empty.")
            changes["title"] = data["title"].strip()
        if "capacity" in data:
            if not isinstance(data["capacity"], int) or data["capacity"] < 1:
                return api_error("capacity must be a positive integer.")
            current = supabase.table("registrations").select("id", count="exact").eq("event_id", event_id).execute()
            if data["capacity"] < (current.count or 0):
                return api_error("Capacity cannot be lower than current registrations.", 409)
            changes["capacity"] = data["capacity"]
        if "status" in data:
            if data["status"] not in ("open", "closed"):
                return api_error("status must be open or closed.")
            changes["status"] = data["status"]
        if not changes:
            return api_error("No event fields to update.")
        updated = supabase.table("events").update(changes).eq("id", event_id).eq("organizer_id", organizer_id).execute()
        return jsonify({"event": updated.data[0]})
    except APIError:
        return db_failure("updating event")


@app.route("/api/registrations", methods=["GET", "POST"])
def create_registration():
    if request.method == "GET":
        event_id = request.args.get("event_id")
        user_id = request.args.get("user_id")
        event_id = valid_uuid(event_id) if event_id else None
        user_id = valid_uuid(user_id) if user_id else None
        if request.args.get("event_id") and not event_id:
            return api_error("event_id must be a valid UUID.")
        if request.args.get("user_id") and not user_id:
            return api_error("user_id must be a valid UUID.")
        if LOCAL_EPHEMERAL:
            return jsonify({"registrations": store.registrations(event_id, user_id)})
        try:
            query = supabase.table("registrations").select("id,user_id,event_id,created_at")
            if event_id:
                query = query.eq("event_id", event_id)
            if user_id:
                query = query.eq("user_id", user_id)
            return jsonify({"registrations": query.order("created_at", desc=True).execute().data})
        except APIError:
            return db_failure("listing registrations")
    data = body()
    event_id, user_id = valid_uuid(data.get("event_id")), valid_uuid(data.get("user_id"))
    if not event_id or not user_id:
        return api_error("event_id and user_id must be valid UUIDs.")
    if LOCAL_EPHEMERAL:
        registration, reason = store.join(event_id, user_id)
        errors = {"missing-event": ("Event not found.", 404), "not-student": ("Student profile not found.", 403), "closed": ("Event is closed.", 409), "duplicate": ("Already registered.", 409), "full": ("Event is full.", 409)}
        if reason: return api_error(*errors[reason])
        return jsonify({"registration": registration}), 201
    try:
        student = supabase.table("users").select("id").eq("id", user_id).in_("role", ["student", "attendee"]).execute().data
        if not student:
            return api_error("Student profile not found.", 403)
        result = supabase.rpc("register_for_event", {"p_event_id": event_id, "p_user_id": user_id}).execute()
        return jsonify({"registration": result.data}), 201
    except APIError as exc:
        message = str(exc).lower()
        status = 409 if any(x in message for x in ("full", "closed", "already registered", "duplicate")) else 502
        if "pgrst202" in message or "register_for_event" in message and "schema cache" in message:
            return api_error("Registration is not enabled yet. Apply backend/migrations/20261230_registration_capacity.sql in the Supabase SQL Editor, then retry.", 503)
        return api_error(str(exc), status)


@app.route("/api/me/registrations", methods=["GET"])
def my_registrations():
    user_id = valid_uuid(request.args.get("user_id"))
    if not user_id:
        return api_error("user_id must be a valid UUID.")
    if LOCAL_EPHEMERAL:
        return jsonify({"registrations": store.registrations(user_id=user_id)})
    try:
        rows = supabase.table("registrations").select("id,user_id,event_id,created_at").eq("user_id", user_id).order("created_at", desc=True).execute().data
        return jsonify({"registrations": rows})
    except APIError:
        return db_failure("listing registrations")


@app.route("/api/registrations/<event_id>", methods=["DELETE"])
def delete_registration(event_id):
    event_id, user_id = valid_uuid(event_id), valid_uuid(request.args.get("user_id"))
    if not event_id or not user_id:
        return api_error("event_id and user_id must be valid UUIDs.")
    if LOCAL_EPHEMERAL:
        return (jsonify({"deleted": True}), 200) if store.delete_registration(event_id, user_id) else api_error("Registration not found.", 404)
    try:
        result = supabase.table("registrations").delete().eq("event_id", event_id).eq("user_id", user_id).execute()
        if not result.data:
            return api_error("Registration not found.", 404)
        return jsonify({"deleted": True})
    except APIError:
        return db_failure("deregistering")


@app.route("/api/events/<event_id>/registrations", methods=["GET"])
def event_registrations(event_id):
    event_id = valid_uuid(event_id)
    organizer_id = valid_uuid(request.args.get("organizer_id"))
    if not event_id or not organizer_id:
        return api_error("event_id and organizer_id must be valid UUIDs.")
    if LOCAL_EPHEMERAL:
        rows = store.applicants(event_id, organizer_id)
        return api_error("Event not found for this organizer.", 404) if rows is None else jsonify({"registrations": rows, "count": len(rows)})
    try:
        event = supabase.table("events").select("id").eq("id", event_id).eq("organizer_id", organizer_id).execute().data
        if not event:
            return api_error("Event not found for this organizer.", 404)
        rows = supabase.table("registrations").select("id,user_id,event_id,created_at").eq("event_id", event_id).order("created_at").execute().data
        ids = list({row["user_id"] for row in rows})
        students = supabase.table("users").select("id,email,role").in_("id", ids).execute().data if ids else []
        by_id = {user["id"]: user for user in students}
        return jsonify({"registrations": [{**row, "student": by_id.get(row["user_id"])} for row in rows], "count": len(rows)})
    except APIError:
        return db_failure("listing event registrations")


if __name__ == "__main__":
    if LOCAL_EPHEMERAL:
        app.run(host="127.0.0.1", port=int(os.environ.get("LOCAL_PORT", "5001")), debug=False)
    else:
        app.run(debug=False)
