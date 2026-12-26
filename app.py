"""Flask controller for the Disaster Relief Resource Finder."""

import os
from datetime import datetime
from urllib.parse import urlsplit

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy import case, or_
from sqlalchemy.exc import SQLAlchemyError

from models import RESOURCE_STATUSES, RESOURCE_TYPES, Resource, db

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "disaster_relief.db")

SAMPLE_RESOURCES = [
    {
        "name": "Marathahalli Community Kitchen",
        "type": "Food",
        "location": "Outer Ring Road, Marathahalli, Bengaluru",
        "description": "Hot cooked meals (rice, dal, sambar) and dry ration packets distributed twice daily from 7:30 AM to 9:00 PM. Infant nutrition packs available on request.",
        "contact_info": "+91 80 4123 4501",
        "status": "Available",
        "verifications": 14,
    },
    {
        "name": "Bellandur Clean Water Tanker Hub",
        "type": "Water",
        "location": "Bellandur Lake Main Gate, Bengaluru",
        "description": "20-liter drinking water canisters and free bottle refills. Reverse-osmosis filtered potable water tested every morning. Bring clean containers if possible.",
        "contact_info": "+91 98450 22190",
        "status": "Available",
        "verifications": 11,
    },
    {
        "name": "NHCE Relief Shelter & Charging Point",
        "type": "Shelter",
        "location": "Kadubeesanahalli, Panathur Main Road, Bengaluru",
        "description": "Indoor auditorium shelter with sleeping mats, blankets, clean restrooms, separate family zone, and emergency phone charging stations.",
        "contact_info": "+91 80 6629 7777",
        "status": "Available",
        "verifications": 19,
    },
    {
        "name": "Whitefield Mobile Medical Unit",
        "type": "Medical",
        "location": "ITPL Main Road, Near Hope Farm, Bengaluru",
        "description": "24/7 emergency triage camp staffed by doctors and paramedics. First aid, tetanus shots, ORS packets, bandages, insulin storage, and blood pressure checks.",
        "contact_info": "+91 80 2845 9911",
        "status": "Available",
        "verifications": 16,
    },
    {
        "name": "Sarjapur Dry Ration Distribution",
        "type": "Food",
        "location": "Sarjapur Road, Opp. Wipro Gate 1, Bengaluru",
        "description": "Family survival kits with 5 kg rice, wheat flour, lentils, cooking oil, biscuits, and ready-to-eat meals. Volunteers assisting elderly residents.",
        "contact_info": "+91 97401 33412",
        "status": "Low Stock",
        "verifications": 7,
    },
    {
        "name": "HSR Layout Emergency Water Station",
        "type": "Water",
        "location": "Sector 2 Community Park, HSR Layout, Bengaluru",
        "description": "Temporary tanker refill station and sealed 1-liter emergency bottles. Next scheduled tanker replenishment arrives at 5:00 PM.",
        "contact_info": "+91 99002 61845",
        "status": "Low Stock",
        "verifications": 5,
    },
    {
        "name": "Koramangala Indoor Stadium Shelter",
        "type": "Shelter",
        "location": "80 Feet Road, Koramangala, Bengaluru",
        "description": "Large municipal emergency shelter with medical desk on site. Currently at full bedding capacity; overflow registration redirected to Indiranagar hall.",
        "contact_info": "+91 80 2553 1082",
        "status": "Out of Stock",
        "verifications": 9,
    },
    {
        "name": "Indiranagar Pharmacy & First-Aid Aid Post",
        "type": "Medical",
        "location": "100 Feet Road, Near CMH Junction, Bengaluru",
        "description": "Essential OTC medications, antibiotics with prescription, sterile dressings, asthma inhalers, and water purification tablets.",
        "contact_info": "+91 80 4115 7020",
        "status": "Low Stock",
        "verifications": 12,
    },
    {
        "name": "Electronic City Phase 1 Relief Canteen",
        "type": "Food",
        "location": "Hosur Road, Electronic City Phase 1, Bengaluru",
        "description": "Volunteer-run kitchen providing warm vegetarian meals, bread packets, fruit, and packaged drinking water for displaced workers and families.",
        "contact_info": "+91 96118 44209",
        "status": "Available",
        "verifications": 8,
    },
    {
        "name": "Yelahanka Safe Drinking Water Point",
        "type": "Water",
        "location": "Yelahanka New Town, Near Bus Stand, Bengaluru",
        "description": "Municipal RO water dispenser powered by backup generator. Free refill access 24 hours a day plus water purification sachets.",
        "contact_info": "+91 80 2856 4410",
        "status": "Available",
        "verifications": 6,
    },
]

STATUS_PRIORITY = case(
    (Resource.status == "Available", 0),
    (Resource.status == "Low Stock", 1),
    (Resource.status == "Out of Stock", 2),
    else_=3,
)


def seed_sample_data() -> int:
    """Populate the database with sample relief resources if it is empty."""
    if Resource.query.first() is not None:
        return 0
    for item in SAMPLE_RESOURCES:
        db.session.add(Resource(**item))
    db.session.commit()
    return len(SAMPLE_RESOURCES)


def query_resources(keyword: str = "", resource_type: str = "", status: str = ""):
    """Build and execute a filtered SQLAlchemy query for relief resources."""
    query = Resource.query

    cleaned_keyword = (keyword or "").strip()
    if cleaned_keyword:
        pattern = f"%{cleaned_keyword}%"
        query = query.filter(
            or_(
                Resource.name.ilike(pattern),
                Resource.location.ilike(pattern),
                Resource.description.ilike(pattern),
            )
        )

    cleaned_type = (resource_type or "").strip()
    if cleaned_type in RESOURCE_TYPES:
        query = query.filter(Resource.type == cleaned_type)

    cleaned_status = (status or "").strip()
    if cleaned_status in RESOURCE_STATUSES:
        query = query.filter(Resource.status == cleaned_status)

    return query.order_by(
        STATUS_PRIORITY,
        Resource.verifications.desc(),
        Resource.updated_at.desc(),
    ).all()


def validate_resource_form(form_data) -> tuple[dict, list[str]]:
    """Validate and normalize form inputs for creating or updating a resource."""
    data = {
        "name": (form_data.get("name") or "").strip(),
        "type": (form_data.get("type") or "").strip(),
        "location": (form_data.get("location") or "").strip(),
        "description": (form_data.get("description") or "").strip(),
        "contact_info": (form_data.get("contact_info") or "").strip(),
        "status": (form_data.get("status") or "Available").strip(),
    }

    errors: list[str] = []
    if not data["name"]:
        errors.append("Resource name is required.")
    elif len(data["name"]) > 120:
        errors.append("Resource name must be 120 characters or fewer.")

    if data["type"] not in RESOURCE_TYPES:
        errors.append("Please select a valid resource category.")

    if not data["location"]:
        errors.append("Location or street address is required.")
    elif len(data["location"]) > 200:
        errors.append("Location must be 200 characters or fewer.")

    if not data["description"]:
        errors.append("Please provide a short description of available supplies or hours.")

    if not data["contact_info"]:
        errors.append("Contact phone number or email is required.")
    elif len(data["contact_info"]) > 120:
        errors.append("Contact info must be 120 characters or fewer.")

    if data["status"] not in RESOURCE_STATUSES:
        errors.append("Please select a valid availability status.")

    return data, errors


def safe_redirect_target(fallback_endpoint: str = "search") -> str:
    """Return a safe local redirect target from the request referrer."""
    next_url = request.form.get("next") or request.referrer or ""
    if next_url:
        parsed = urlsplit(next_url)
        if not parsed.netloc and parsed.path.startswith("/"):
            return f"{parsed.path}?{parsed.query}" if parsed.query else parsed.path
        if parsed.netloc == request.host and parsed.path.startswith("/"):
            return f"{parsed.path}?{parsed.query}" if parsed.query else parsed.path
    return url_for(fallback_endpoint)


def get_summary_stats() -> dict:
    """Aggregate dashboard metrics for the landing and results views."""
    all_resources = Resource.query.all()
    type_counts = {rtype: 0 for rtype in RESOURCE_TYPES}
    status_counts = {rstatus: 0 for rstatus in RESOURCE_STATUSES}
    total_verifications = 0

    for item in all_resources:
        if item.type in type_counts:
            type_counts[item.type] += 1
        if item.status in status_counts:
            status_counts[item.status] += 1
        total_verifications += item.verifications or 0

    return {
        "total": len(all_resources),
        "available": status_counts["Available"],
        "low_stock": status_counts["Low Stock"],
        "out_of_stock": status_counts["Out of Stock"],
        "verifications": total_verifications,
        "by_type": type_counts,
        "by_status": status_counts,
    }


def create_app(test_config: dict | None = None) -> Flask:
    """Application factory configuring Flask, SQLAlchemy, routes, and errors."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "nhce-disaster-relief-dev-key"),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    @app.context_processor
    def inject_globals():
        return {
            "resource_types": RESOURCE_TYPES,
            "resource_statuses": RESOURCE_STATUSES,
            "current_year": datetime.now().year,
        }

    @app.route("/")
    def index():
        stats = get_summary_stats()
        recent_resources = (
            Resource.query.order_by(STATUS_PRIORITY, Resource.updated_at.desc())
            .limit(6)
            .all()
        )
        return render_template(
            "index.html",
            stats=stats,
            recent_resources=recent_resources,
        )

    @app.route("/search")
    def search():
        keyword = (request.args.get("q") or "").strip()
        selected_type = (request.args.get("type") or "").strip()
        selected_status = (request.args.get("status") or "").strip()

        if selected_type not in RESOURCE_TYPES:
            selected_type = ""
        if selected_status not in RESOURCE_STATUSES:
            selected_status = ""

        resources = query_resources(
            keyword=keyword,
            resource_type=selected_type,
            status=selected_status,
        )
        stats = get_summary_stats()
        return render_template(
            "results.html",
            resources=resources,
            keyword=keyword,
            selected_type=selected_type,
            selected_status=selected_status,
            stats=stats,
        )

    @app.route("/add", methods=["GET", "POST"])
    def add_resource():
        if request.method == "POST":
            form_data, errors = validate_resource_form(request.form)
            if errors:
                for error in errors:
                    flash(error, "error")
                return render_template("add.html", form_data=form_data), 400

            try:
                resource = Resource(**form_data)
                db.session.add(resource)
                db.session.commit()
                flash(
                    f'"{resource.name}" has been added and is now live for the community.',
                    "success",
                )
                return redirect(url_for("search", q=resource.name))
            except SQLAlchemyError:
                db.session.rollback()
                flash(
                    "Unable to save the resource due to a database error. Please try again.",
                    "error",
                )
                return render_template("add.html", form_data=form_data), 500

        prefill_type = (request.args.get("type") or "").strip()
        initial_data = {
            "name": "",
            "type": prefill_type if prefill_type in RESOURCE_TYPES else "",
            "location": "",
            "description": "",
            "contact_info": "",
            "status": "Available",
        }
        return render_template("add.html", form_data=initial_data)

    @app.route("/resource/<int:resource_id>/edit", methods=["GET", "POST"])
    def edit_resource(resource_id: int):
        resource = db.get_or_404(Resource, resource_id)

        if request.method == "POST":
            form_data, errors = validate_resource_form(request.form)
            if errors:
                for error in errors:
                    flash(error, "error")
                return (
                    render_template(
                        "edit.html", resource=resource, form_data=form_data
                    ),
                    400,
                )

            try:
                resource.name = form_data["name"]
                resource.type = form_data["type"]
                resource.location = form_data["location"]
                resource.description = form_data["description"]
                resource.contact_info = form_data["contact_info"]
                resource.status = form_data["status"]
                db.session.commit()
                flash(f'"{resource.name}" was updated successfully.', "success")
                return redirect(url_for("search", q=resource.name))
            except SQLAlchemyError:
                db.session.rollback()
                flash("Could not update the resource. Please try again.", "error")
                return (
                    render_template(
                        "edit.html", resource=resource, form_data=form_data
                    ),
                    500,
                )

        form_data = {
            "name": resource.name,
            "type": resource.type,
            "location": resource.location,
            "description": resource.description,
            "contact_info": resource.contact_info,
            "status": resource.status,
        }
        return render_template("edit.html", resource=resource, form_data=form_data)

    @app.route("/resource/<int:resource_id>/status", methods=["POST"])
    def update_status(resource_id: int):
        resource = db.get_or_404(Resource, resource_id)
        new_status = (request.form.get("status") or "").strip()

        if new_status not in RESOURCE_STATUSES:
            flash("Invalid availability status selected.", "error")
            return redirect(safe_redirect_target()), 400

        try:
            resource.status = new_status
            db.session.commit()
            flash(
                f'Status for "{resource.name}" updated to {new_status}.',
                "success",
            )
        except SQLAlchemyError:
            db.session.rollback()
            flash("Could not update status due to a database error.", "error")

        return redirect(safe_redirect_target())

    @app.route("/resource/<int:resource_id>/verify", methods=["POST"])
    def verify_resource(resource_id: int):
        resource = db.get_or_404(Resource, resource_id)
        try:
            resource.verifications = (resource.verifications or 0) + 1
            db.session.commit()
            flash(
                f'Thank you for verifying "{resource.name}" ({resource.verifications} confirmations).',
                "success",
            )
        except SQLAlchemyError:
            db.session.rollback()
            flash("Could not record verification. Please try again.", "error")

        return redirect(safe_redirect_target())

    @app.route("/resource/<int:resource_id>/delete", methods=["POST"])
    def delete_resource(resource_id: int):
        resource = db.get_or_404(Resource, resource_id)
        resource_name = resource.name
        try:
            db.session.delete(resource)
            db.session.commit()
            flash(f'"{resource_name}" has been removed.', "success")
        except SQLAlchemyError:
            db.session.rollback()
            flash("Could not delete the resource. Please try again.", "error")

        return redirect(safe_redirect_target())

    @app.route("/api/resources")
    def api_resources():
        keyword = request.args.get("q", "")
        resource_type = request.args.get("type", "")
        status = request.args.get("status", "")
        resources = query_resources(
            keyword=keyword, resource_type=resource_type, status=status
        )
        return jsonify(
            {
                "count": len(resources),
                "resources": [r.to_dict() for r in resources],
            }
        )

    @app.errorhandler(404)
    def page_not_found(_error):
        return render_template("error.html", code=404, title="Page Not Found", message="The resource or page you requested could not be found."), 404

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return render_template("error.html", code=500, title="Server Error", message="Something went wrong while processing your request. Please try again."), 500

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            seed_sample_data()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
