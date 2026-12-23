"""FB-15: run a local demo with 100 donations in a temporary database."""
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from werkzeug.security import generate_password_hash

from foodbridge import create_app
from foodbridge.db import get_db, init_db


# Ten fictional pickup counters operated by one donor. Keeping all listings
# together lets both the donor and the charity browse 100 rows for FB-14.
DISTRICTS = (
    "Kadıköy", "Beşiktaş", "Üsküdar", "Şişli", "Beyoğlu",
    "Fatih", "Bakırköy", "Maltepe", "Ataşehir", "Sarıyer",
)

# Unit, base quantity, ingredient information, storage note and ten foods.
# These are illustrative labels for the prototype, not real product data.
FOODS = (
    ("items", 12, "Wheat, sesame", "Store covered", (
        "Sesame simit", "Wholegrain simit", "Mini sesame rolls", "Sesame breadsticks",
        "Sesame flatbread", "Sesame toast bread", "Sesame sandwich buns",
        "Sesame crackers", "Sesame bagels", "Sesame pita bread",
    )),
    ("portions", 8, "Vegetable stock, onion, olive oil", "Keep refrigerated", (
        "Red lentil soup", "Tomato soup", "Carrot soup", "Pumpkin soup",
        "Green lentil soup", "Chickpea soup", "Spinach soup", "Potato soup",
        "Mushroom soup", "Leek soup",
    )),
    ("kg", 4, "Fresh fruit", "Store in a cool place", (
        "Seasonal fruit box", "Red apples", "Green pears", "Mandarins", "Oranges",
        "Pomegranates", "Fresh figs", "Green grapes", "Yellow plums", "Peaches",
    )),
    ("portions", 6, "Wheat, milk, eggs", "Keep refrigerated", (
        "Spinach börek", "Cheese börek", "Potato börek", "Leek börek",
        "Mushroom börek", "Courgette börek", "Vegetable quiche", "Tomato tart",
        "Herb and cheese pie", "Feta rolls",
    )),
    ("kg", 5, "Fresh produce", "Keep away from direct sunlight", (
        "Fresh tomatoes", "Cucumbers", "Green peppers", "Carrots", "Courgettes",
        "Aubergines", "Potatoes", "Red onions", "Sweet peppers", "Cherry tomatoes",
    )),
    ("items", 9, "Wheat, yeast", "Store covered", (
        "Olive bread", "Sourdough loaves", "Pide bread", "Herb focaccia",
        "Whole wheat rolls", "Village bread", "Bread rolls", "Mini baguettes",
        "Lavash flatbread", "White sandwich bread",
    )),
    ("litres", 3, "Fruit juice", "Keep refrigerated", (
        "Apple juice", "Orange juice", "Sour cherry juice", "Peach juice",
        "Pomegranate juice", "Grape juice", "Apricot juice", "Pear juice",
        "Mandarin juice", "Mixed fruit juice",
    )),
    ("portions", 10, "Rice, olive oil, onion", "Keep refrigerated", (
        "Chickpea pilaf", "Lentil pilaf", "Vegetable pilaf", "Stuffed peppers",
        "Stuffed vine leaves", "Rice with peas", "Tomato rice", "Mushroom rice",
        "Stuffed courgettes", "Cabbage rolls",
    )),
    ("items", 7, "Wheat, milk, eggs", "Keep refrigerated", (
        "Apple tart", "Lemon cake slices", "Chocolate muffins", "Vanilla cupcakes",
        "Cinnamon rolls", "Apricot buns", "Carrot muffins", "Butter croissants",
        "Cherry pie slices", "Banana bread slices",
    )),
    ("kg", 2, "Milk", "Keep refrigerated", (
        "Plain yoghurt", "Strained yoghurt", "Sheep milk yoghurt", "Goat milk yoghurt",
        "White cheese", "Kaşar cheese", "Fresh curd cheese", "String cheese",
        "Cream cheese", "Labneh",
    )),
)


def sample_listings(donor_id, start):
    """Interleave categories by deadline, rotating locations for each batch."""
    for batch in range(len(DISTRICTS)):
        for category, (unit, base, ingredients, storage, titles) in enumerate(FOODS):
            counter = (batch + category) % len(DISTRICTS)
            location = f"Demo counter {counter + 1}, {DISTRICTS[counter]}"
            position = batch * len(FOODS) + category
            deadline = start + timedelta(hours=2, minutes=10 * position)
            yield (donor_id, titles[batch], base + batch, unit, location,
                   deadline.strftime("%Y-%m-%dT%H:%M"), ingredients, storage)


def seed_demo():
    db = get_db()
    # init_db drops tables. Refuse to initialise an existing database.
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
        raise RuntimeError("The demo requires an empty database.")
    init_db()
    password = generate_password_hash("FoodDemo26!")
    for role, org in [
        ("donor", "Orchard Kitchen"), ("charity", "Neighbourhood Pantry"),
        ("admin", "FoodBridge Team")
    ]:
        db.execute(
            """INSERT INTO users (email, password_hash, org_name, role, status)
               VALUES (?, ?, ?, ?, 'approved')""",
            (role + "@example.com", password, org, role),
        )
    donor_id = db.execute("SELECT id FROM users WHERE role='donor'").fetchone()["id"]
    db.executemany(
        """INSERT INTO listings (donor_id,title,quantity,unit,pickup_location,
           pickup_deadline,allergens,storage_notes)
           VALUES (?,?,?,?,?,?,?,?)""",
        sample_listings(donor_id, datetime.now()),
    )
    db.commit()


if __name__ == "__main__":
    import webbrowser
    from werkzeug.serving import make_server

    with TemporaryDirectory() as folder:
        demo = create_app({"DATABASE": str(Path(folder) / "preview.db")})
        with demo.app_context():
            seed_demo()
        print("Demo accounts: donor, charity or admin @example.com. Password: FoodDemo26!")
        with make_server("127.0.0.1", 0, demo, threaded=True) as server:
            url = f"http://127.0.0.1:{server.server_port}/"
            print(f"FoodBridge demo at {url} (Ctrl+C to stop)")
            webbrowser.open(url)
            server.serve_forever()
