from cs50 import SQL
from flask import Flask, redirect, render_template, request, flash, session
from helpers import lookup, search, username_exists_in_db, get_graded_multiplier, get_all_graded_values
from werkzeug.security import check_password_hash, generate_password_hash

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///marketgrade.db")

app = Flask(__name__)
app.secret_key = "cs50_secret" # Required for flash messages

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/search", methods=["POST"])
def search_cards():
    query = request.form.get("symbol")
    if not query:
        flash("Please enter a card name.")
        return redirect("/")

    # The helpers.search function is now lean (no prices)
    results = search(query)
    
    if not results:
        flash("No cards found.")
        return redirect("/")

    # REMOVED: The price calculation loop. 
    # We only do the math in /quote and /collection where the data actually exists.
        
    return render_template("search_results.html", cards=results, query=query)

@app.route("/quote/<card_id>")
def quote(card_id):
    card_data = lookup(card_id)
    if not card_data: return redirect("/")
    
    # Inject full valuation scale
    card_data["all_grades"] = get_all_graded_values(card_data["price"], card_data.get("pop_report", 0))
    return render_template("quoted.html", card=card_data, is_saved=False)

@app.route("/details/<int:card_id>")
def details(card_id):
    user_id = session.get("user_id")
    rows = db.execute("SELECT * FROM collection WHERE id = ? AND user_id = ?", card_id, user_id)
    
    if not rows:
        return redirect("/collection")

    card = rows[0]
    card["set"] = card["set_name"]
    
    # FIX: Handle empty strings or None values for pop_report and price
    raw_pop = card.get("pop_report")
    if raw_pop is None or str(raw_pop).strip() == "":
        pop_val = 0
    else:
        try:
            pop_val = int(raw_pop)
        except ValueError:
            pop_val = 0

    try:
        price_val = float(card.get("price", 0))
    except (ValueError, TypeError):
        price_val = 0.0
    
    # Calculate the table using the safe values
    card["all_grades"] = get_all_graded_values(price_val, pop_val)
    
    return render_template("quoted.html", card=card, is_saved=True)

@app.route("/save", methods=["POST"])
def save():
    user_id = session.get("user_id")
    if not user_id:
        return redirect("/login")

    # 1. Get the data from the form
    name = request.form.get("name")
    
    # SAFE PRICE CONVERSION
    raw_price = request.form.get("price")
    try:
        price = float(raw_price) if raw_price and str(raw_price).strip() != "" else 0.0
    except ValueError:
        price = 0.0

    # SAFE POP_REPORT CONVERSION (The specific fix for your crash)
    raw_pop = request.form.get("pop_report")
    try:
        pop = int(raw_pop) if raw_pop and str(raw_pop).strip() != "" else 0
    except ValueError:
        pop = 0
    
    # 2. Calculate the PSA 10 value ONCE
    multiplier = get_graded_multiplier(pop)
    graded_price = price * multiplier

    # 3. Store EVERYTHING in the DB
    db.execute("""
        INSERT INTO collection (user_id, name, price, image, set_name, pop_report, graded_target_price) 
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, user_id, name, price, request.form.get("image"), request.form.get("set_name"), pop, graded_price)

    return redirect("/collection")

@app.route("/collection")
def collection():
    user_id = session.get("user_id")
    if not user_id: return redirect("/login")

    # Only fetch what is actually shown in the table
    cards = db.execute("""
        SELECT id, name, image, price, graded_target_price 
        FROM collection 
        WHERE user_id = ?
    """, user_id)
    
    return render_template("collection.html", cards=cards)

@app.route("/delete/<int:card_id>", methods=["POST"])
def delete_card(card_id):
    user_id = session.get("user_id")
    if not user_id:
        flash("Log in to modify your collection.")
        return redirect("/login")

    # Delete the card only if it belongs to the logged-in user
    db.execute("DELETE FROM collection WHERE id = ? AND user_id = ?", card_id, user_id)
    flash("Card deleted from your collection.")
    return redirect("/collection")

@app.route("/register", methods=["GET", "POST"])
def register():
    """Register user"""
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not username or username_exists_in_db(db, username):
            flash("Username unavailable or blank.")
            return redirect("/register")
        
        elif not password or not confirmation or password != confirmation:
            flash("Passwords must match and cannot be blank.")
            return redirect("/register")

        hashed_password = generate_password_hash(password)

        db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", username, hashed_password)
        flash("Registered! Please log in.")
        return redirect("/login")

    else:
        return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""
    session.clear()

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            flash("Must provide username and password.")
            return redirect("/login")

        rows = db.execute("SELECT * FROM users WHERE username = ?", username)

        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            flash("Invalid username and/or password.")
            return redirect("/login")

        session["user_id"] = rows[0]["id"]
        return redirect("/")

    else:
        return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")