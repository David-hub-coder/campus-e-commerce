from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.models import Product, User
from app.utils.security import admin_required, validate_csrf


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def dashboard():
    """Renders the admin dashboard with system statistics."""
    stats = {
        "users": User.query.count(),
        "products": Product.query.count(),
    }
    users = User.query.order_by(User.created_at.desc()).all()
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template("admin/dashboard.html", stats=stats, users=users, products=products)


@admin_bp.route("/products/create", methods=["GET", "POST"])
@admin_required
def create_product():
    """Handles the creation of a new product by an admin."""
    if request.method == "POST":
        if not validate_csrf():
            flash("Invalid CSRF token. Please try again.", "danger")
            return redirect(url_for("admin.create_product"))

        form_data, errors = _validate_product_form(request.form)
        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template("admin/product_form.html", product=form_data)

        product = Product(**form_data)
        db.session.add(product)
        db.session.commit()
        flash("Product created.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("admin/product_form.html", product=None)


@admin_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_product(product_id):
    """Handles the editing of an existing product's details."""
    product = Product.query.get_or_404(product_id)
    if request.method == "POST":
        if not validate_csrf():
            flash("Invalid CSRF token. Please try again.", "danger")
            return redirect(url_for("admin.edit_product", product_id=product_id))

        form_data, errors = _validate_product_form(request.form)
        if errors:
            for error in errors:
                flash(error, "danger")
            draft_product = type("DraftProduct", (), form_data)
            return render_template("admin/product_form.html", product=draft_product)

        product.name = form_data["name"]
        product.description = form_data["description"]
        product.price = form_data["price"]
        product.stock = form_data["stock"]
        db.session.commit()
        flash("Product updated.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("admin/product_form.html", product=product)


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def delete_product(product_id):
    """Deletes a product from the catalog."""
    if not validate_csrf():
        flash("Invalid CSRF token. Please try again.", "danger")
        return redirect(url_for("admin.dashboard"))

    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted.", "info")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def update_user_role(user_id):
    """Updates a user's role (e.g., from customer to admin or vice versa)."""
    if not validate_csrf():
        flash("Invalid CSRF token. Please try again.", "danger")
        return redirect(url_for("admin.dashboard"))

    user = User.query.get_or_404(user_id)
    role = request.form.get("role", "customer")
    if role not in {"admin", "customer"}:
        flash("Invalid role selection.", "danger")
        return redirect(url_for("admin.dashboard"))

    user.role = role
    db.session.commit()
    flash("User role updated.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id):
    """Deletes a user account, preventing self-deletion for the current admin."""
    from flask import g

    if not validate_csrf():
        flash("Invalid CSRF token. Please try again.", "danger")
        return redirect(url_for("admin.dashboard"))

    user = User.query.get_or_404(user_id)
    if user.id == g.current_user.id:
        flash("You cannot delete your own admin account while logged in.", "danger")
        return redirect(url_for("admin.dashboard"))

    db.session.delete(user)
    db.session.commit()
    flash("User deleted.", "info")
    return redirect(url_for("admin.dashboard"))


def _validate_product_form(form):
    """Validates product form data and returns parsed generic dict with any errors."""
    name = form.get("name", "").strip()
    description = form.get("description", "").strip()
    price_raw = form.get("price", "").strip()
    stock_raw = form.get("stock", "").strip()
    errors = []

    if len(name) < 3 or len(name) > 120:
        errors.append("Product name must be between 3 and 120 characters.")

    if len(description) < 10 or len(description) > 2000:
        errors.append("Description must be between 10 and 2000 characters.")

    # Attempt to convert price to a float and validate it is non-negative
    try:
        price = float(price_raw)
        if price < 0:
            errors.append("Price cannot be negative.")
    except ValueError:
        errors.append("Price must be a valid number.")
        price = 0

    if not stock_raw.isdigit():
        errors.append("Stock must be a non-negative whole number.")
        stock = 0
    else:
        stock = int(stock_raw)

    return {
        "name": name,
        "description": description,
        "price": round(price, 2),
        "stock": stock,
    }, errors
