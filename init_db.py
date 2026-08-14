"""
Initialize the database: create all tables (via SQLAlchemy metadata)
and optionally seed with demo data.

Run with: python -m database.init_db
"""

from database.connection import engine, Base, SessionLocal

# Import all models so they're registered on Base.metadata
from models.user import User, UserRole
from models.restaurant import Restaurant
from models.menu_item import MenuItem, MenuCategory, AvailabilityStatus
from models.schedule import Schedule, DayOfWeek, MealType
from models.order_history import OrderHistory

from auth.hashing import hash_password


def init_db():
    print("Creating all tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created.")


def seed_demo_data():
    db = SessionLocal()
    try:
        if db.query(User).first():
            print("Demo data already exists, skipping seed.")
            return

        print("Seeding demo data...")

        # Restaurant admin user
        admin = User(
            name="Spice Garden Admin",
            email="admin@spicegarden.com",
            password_hash=hash_password("admin123"),
            role=UserRole.restaurant_admin,
        )

        # Customer user
        customer = User(
            name="Arun Kumar",
            email="arun@example.com",
            password_hash=hash_password("customer123"),
            role=UserRole.customer,
        )

        db.add_all([admin, customer])
        db.flush()

        restaurant = Restaurant(
            name="Spice Garden",
            owner_id=admin.id,
            description="Authentic South Indian meals & briyani",
            address="MG Road, Bangalore",
            is_active=True,
        )
        db.add(restaurant)
        db.flush()

        menu_items = [
            MenuItem(
                restaurant_id=restaurant.id,
                food_name="Chicken Briyani",
                price=180.00,
                category=MenuCategory.briyani,
                availability=AvailabilityStatus.available,
            ),
            MenuItem(
                restaurant_id=restaurant.id,
                food_name="Veg Meals",
                price=90.00,
                category=MenuCategory.meals,
                availability=AvailabilityStatus.available,
            ),
            MenuItem(
                restaurant_id=restaurant.id,
                food_name="Idli Sambar",
                price=50.00,
                category=MenuCategory.south_indian,
                availability=AvailabilityStatus.available,
            ),
            MenuItem(
                restaurant_id=restaurant.id,
                food_name="Paneer Butter Masala",
                price=140.00,
                category=MenuCategory.north_indian,
                availability=AvailabilityStatus.available,
            ),
        ]
        db.add_all(menu_items)
        db.commit()

        print("Demo data seeded successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    seed_demo_data()
