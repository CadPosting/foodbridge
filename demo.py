"""Run a local-only demo with fictional data in a fresh temporary database."""
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from werkzeug.security import generate_password_hash

from foodbridge import create_app
from foodbridge.db import get_db, init_db


def seed_demo():
    init_db()
    db = get_db()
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
    for i, (title, amount, unit, area, ingredients, storage) in enumerate([
        ("Simit and sesame rolls", 18, "items", "Kadıköy", "Wheat, sesame", "Store covered"),
        ("Red lentil soup", 12, "portions", "Beşiktaş", "Lentils, carrots, onion", "Keep refrigerated"),
        ("Seasonal fruit box", 6, "kg", "Üsküdar", "Apples and pears", "Store in a cool place"),
        ("Vegetable börek", 8, "portions", "Şişli", "Wheat, milk, eggs", "Keep refrigerated"),
        ("Fresh tomatoes", 9, "kg", "Beyoğlu", "Tomatoes", "Keep out of direct sunlight"),
        ("Olive bread", 5, "items", "Fatih", "Wheat, olives", "Store covered"),
    ]):
        deadline = datetime.now() + timedelta(hours=2 + 3*i)
        db.execute(
            """INSERT INTO listings (donor_id,title,quantity,unit,pickup_location,
               pickup_deadline,allergens,storage_notes)
               VALUES (1,?,?,?,?,?,?,?)""",
            (title, amount, unit, f"Demo counter {i+1}, {area}",
             deadline.strftime("%Y-%m-%dT%H:%M"), ingredients, storage),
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
