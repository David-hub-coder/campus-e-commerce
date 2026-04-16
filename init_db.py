import bcrypt

from app import create_app
from app.extensions import db
from app.models import Product, User

app = create_app()


def hash_password(value):
    """Hashes a plaintext password using bcrypt before storing it."""
    return bcrypt.hashpw(value.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


with app.app_context():
    db.drop_all()
    db.create_all()

    admin = User(
        username="admin",
        email="admin@example.com",
        password=hash_password("Admin123!"),
        role="admin",
    )
    customer = User(
        username="alice",
        email="alice@example.com",
        password=hash_password("Customer123!"),
        role="customer",
    )

    products = [
        Product(
            name="Secure Coding Handbook",
            description="A practical guide for students learning secure software development and web application defense.",
            price=29.99,
            stock=15,
        ),
        Product(
            name="USB Lab Toolkit",
            description="A reliable toolkit for networking and operating systems lab sessions, packaged for academic use.",
            price=49.50,
            stock=10,
        ),
        Product(
            name="Campus Hoodie",
            description="An official faculty hoodie designed for comfortable late-night project work and study sessions.",
            price=35.00,
            stock=20,
        ),
    ]

    db.session.add_all([admin, customer, *products])
    db.session.commit()

    print("Database initialized with secure demo data.")
