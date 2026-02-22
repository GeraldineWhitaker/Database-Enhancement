# Geraldine Whitaker
# This file acts as the controller layer, coordinating between temples, algorithmic logic, and MongoDB data storage

from flask import Flask, render_template, request, redirect, url_for, flash

from database import MongoDBHandler
from Algorithms import Algorithms
from Dog import Dog
from Monkey import Monkey

app = Flask(__name__)
app.secret_key = "secret_key"
db = MongoDBHandler()


# Builds Algorithms object to work with most current data from MongoDB
def build_alg() -> Algorithms:
    dogs = db.get_all_dogs()
    monkeys = db.get_all_monkeys()
    return Algorithms(dogs, monkeys)


# Render home page
@app.get("/")
def dashboard():
    return render_template("index.html")


# List all dogs
@app.get("/dogs")
def dogs_list():
    dogs = db.get_all_dogs()
    return render_template("animals_list.html", title="Dogs", animals=dogs)


# List all monkeys
@app.get("/monkeys")
def monkeys_list():
    monkeys = db.get_all_monkeys()
    return render_template("animals_list.html", title="Monkeys", animals=monkeys)


# List all unreserved animals
@app.get("/unreserved")
def unreserved_list():
    animals = db.get_unreserved_animals()
    return render_template("animals_list.html", title="Unreserved Animals", animals=animals)


# Handles GET and POST for intaking a dog
@app.route("/add_dog", methods=["GET", "POST"])
def add_dog():
    if request.method == "POST":
        try:
            # Create a Dog object from user input
            dog = Dog(
                request.form.get("name", ""),
                request.form.get("breed", ""),
                request.form.get("gender", ""),
                int(request.form.get("age", "0") or 0),
                float(request.form.get("weight", "0") or 0),
                request.form.get("acquisition_date", ""),
                request.form.get("acquisition_country", ""),
                request.form.get("training_status", ""),
                False,
                request.form.get("in_service_country", "")
            )
            # Attempt to insert into MongoDB
            ok = db.add_animal(dog)
            if not ok:
                flash("This animal name already exists in the system.")
                return redirect(url_for("add_dog"))

            flash(f"{dog.name} has been added.")
            return redirect(url_for("dogs_list"))

        except Exception as e:
            flash(f"Error: {e}")
            return redirect(url_for("add_dog"))

    return render_template("add_dog.html")


# Handles GET and POST for intaking a monkey
@app.route("/add_monkey", methods=["GET", "POST"])
def add_monkey():
    if request.method == "POST":
        try:
            # Create a Monkey object from user input
            monkey = Monkey(
                request.form.get("name", ""),
                request.form.get("species", ""),
                request.form.get("gender", ""),
                int(request.form.get("age", "0") or 0),
                float(request.form.get("weight", "0") or 0),
                request.form.get("acquisition_date", ""),
                request.form.get("acquisition_country", ""),
                request.form.get("training_status", ""),
                False,
                request.form.get("in_service_country", ""),
                float(request.form.get("tail_length", "0") or 0),
                float(request.form.get("height", "0") or 0),
                float(request.form.get("body_length", "0") or 0),
            )
            # Attempt to insert into MongoDB
            ok = db.add_animal(monkey)
            if not ok:
                flash("This animal name already exists in the system.")
                return redirect(url_for("add_monkey"))

            flash(f"{monkey.name} has been added.")
            return redirect(url_for("monkeys_list"))

        # Display error message if unsuccessful
        except Exception as e:
            flash(f"Error: {e}")
            return redirect(url_for("add_monkey"))

    return render_template("add_monkey.html", allowed_species=Monkey.ALLOWED_SPECIES)


@app.route("/reserve", methods=["GET", "POST"])
def reserve():
    message = ""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        alg = build_alg()

        # Attempt reservation and return status message
        result = alg.reserve_by_name(name)
        message = result

        # If successful, update database
        if "has been reserved" in result:
            db.update_reservation_by_name(name, True)

    return render_template("reserve.html", message=message)


# Render Training page
@app.get("/training")
def training_page():
    alg = build_alg()
    animals = alg.dogs + alg.monkeys
    return render_template("training.html", animals=animals)


@app.post("/training/advance")
def training_advance():
    name = request.form.get("name", "").strip()
    vet_cleared = request.form.get("vet_cleared") == "on"
    alg = build_alg()
    animal = alg.get_by_name(name)

    # Return message if animal not found
    if not animal:
        flash(f"{name} not found.")
        return redirect(url_for("training_page"))

    # Vet clearance required before training
    if animal.training_status == "intake" and not vet_cleared:
        flash("Cannot advance. Animal must be vet-cleared to begin training.")
        return redirect(url_for("training_page"))

    # Track before and after status to ensure database is only updated after change
    before = animal.training_status
    msg = alg.advance_training(name)
    flash(msg)

    # Change training status in database once updated
    if animal.training_status != before:
        db.update_training_status_by_name(name, animal.training_status)

    return redirect(url_for("training_page"))


@app.route("/search", methods=["GET", "POST"])
def search():
    results = None
    criteria = {}

    # read and strip whitespace from fields
    if request.method == "POST":
        species_or_type = request.form.get("species_or_type", "").strip() or None
        training_status = request.form.get("training_status", "").strip() or None
        reserved_raw = request.form.get("reserved", "").strip().lower()
        acquisition_country = request.form.get("acquisition_country", "").strip() or None
        in_service_country = request.form.get("in_service_country", "").strip() or None

        # Change reserved input to boolean or None
        reserved = None
        if reserved_raw in ("yes", "y", "true"):
            reserved = True
        elif reserved_raw in ("no", "n", "false"):
            reserved = False

        # Run search
        alg = build_alg()
        results = alg.search(
            species_or_type=species_or_type,
            training_status=training_status,
            reserved=reserved,
            acquisition_country=acquisition_country,
            in_service_country=in_service_country
        )

        # Keep search criteria to show what user typed
        criteria = {
            "species_or_type": species_or_type or "",
            "training_status": training_status or "",
            "reserved": reserved_raw,
            "acquisition_country": acquisition_country or "",
            "in_service_country": in_service_country or ""
        }

    return render_template("search.html", results=results, criteria=criteria)


if __name__ == "__main__":
    app.run()
