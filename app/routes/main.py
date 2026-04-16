from flask import Blueprint, render_template

from app.models import Product


main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Renders the landing page with recently added products."""
    products = Product.query.order_by(Product.created_at.desc()).limit(6).all()
    return render_template("index.html", products=products)
