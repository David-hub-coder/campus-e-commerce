from sqlalchemy import or_
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.models import CartItem, Order, OrderItem, Product
from app.utils.security import login_required, validate_csrf


shop_bp = Blueprint("shop", __name__, url_prefix="/shop")


@shop_bp.route("/")
def catalog():
    """Displays the product catalog and handles search queries."""
    query = request.args.get("q", "").strip()
    products_query = Product.query.order_by(Product.created_at.desc())

    if query:
        search_term = f"%{query}%"
        products_query = products_query.filter(
            or_(Product.name.ilike(search_term), Product.description.ilike(search_term))
        )

    products = products_query.all()
    return render_template("shop/catalog.html", products=products, query=query)


@shop_bp.route("/products/<int:product_id>")
def product_detail(product_id):
    """Shows detailed information about a specific product."""
    product = Product.query.get_or_404(product_id)
    return render_template("shop/product_detail.html", product=product)


@shop_bp.route("/cart")
@login_required
def view_cart():
    """Displays the user's shopping cart and its total value."""
    from flask import g

    cart_items = CartItem.query.filter_by(user_id=g.current_user.id).all()
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render_template("shop/cart.html", cart_items=cart_items, total=total)


@shop_bp.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id):
    """Adds a specific quantity of a product to the user's shopping cart."""
    from flask import g

    if not validate_csrf():
        flash("Invalid CSRF token. Please try again.", "danger")
        return redirect(url_for("shop.product_detail", product_id=product_id))

    product = Product.query.get_or_404(product_id)
    quantity_raw = request.form.get("quantity", "1").strip()

    # Validate that the quantity is a positive integer
    if not quantity_raw.isdigit():
        flash("Quantity must be a positive whole number.", "danger")
        return redirect(url_for("shop.product_detail", product_id=product_id))

    quantity = int(quantity_raw)
    if quantity < 1:
        flash("Quantity must be at least 1.", "danger")
        return redirect(url_for("shop.product_detail", product_id=product_id))

    existing_quantity = quantity
    cart_item = CartItem.query.filter_by(user_id=g.current_user.id, product_id=product_id).first()
    if cart_item:
        existing_quantity += cart_item.quantity

    # Check if adding this completely exhausts available stock
    if existing_quantity > product.stock:
        flash("Requested quantity exceeds available stock.", "danger")
        return redirect(url_for("shop.product_detail", product_id=product_id))

    # Update existing cart item or create a new one
    if cart_item:
        cart_item.quantity = existing_quantity
    else:
        cart_item = CartItem(user_id=g.current_user.id, product_id=product_id, quantity=quantity)
        db.session.add(cart_item)

    db.session.commit()
    flash("Item added to cart.", "success")
    return redirect(url_for("shop.view_cart"))


@shop_bp.route("/cart/remove/<int:item_id>", methods=["POST"])
@login_required
def remove_from_cart(item_id):
    """Removes a specified item from the user's shopping cart."""
    from flask import g

    if not validate_csrf():
        flash("Invalid CSRF token. Please try again.", "danger")
        return redirect(url_for("shop.view_cart"))

    cart_item = CartItem.query.get_or_404(item_id)
    if cart_item.user_id != g.current_user.id:
        flash("You cannot modify another user's cart.", "danger")
        return redirect(url_for("shop.view_cart"))

    db.session.delete(cart_item)
    db.session.commit()
    flash("Item removed from cart.", "info")
    return redirect(url_for("shop.view_cart"))


@shop_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    """Handles the checkout process, converting cart items to a completed order."""
    from flask import g

    cart_items = CartItem.query.filter_by(user_id=g.current_user.id).all()
    if not cart_items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("shop.catalog"))

    total = sum(item.product.price * item.quantity for item in cart_items)

    if request.method == "POST":
        if not validate_csrf():
            flash("Invalid CSRF token. Please try again.", "danger")
            return redirect(url_for("shop.checkout"))

        # Verify that we still have enough stock before proceeding
        for item in cart_items:
            if item.quantity > item.product.stock:
                flash(f"Insufficient stock for {item.product.name}.", "danger")
                return redirect(url_for("shop.view_cart"))

        # Create the main order record
        order = Order(user_id=g.current_user.id, total_amount=total, status="Placed")
        db.session.add(order)
        db.session.flush() # Flush to get the order ID for OrderItem entries

        # Process each cart item: create OrderItem, deduct stock, and empty cart
        for item in cart_items:
            order_item = OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price_at_purchase=item.product.price,
            )
            db.session.add(order_item)
            item.product.stock -= item.quantity
            db.session.delete(item)

        db.session.commit()
        flash("Order placed successfully.", "success")
        return redirect(url_for("shop.orders"))

    return render_template("shop/checkout.html", cart_items=cart_items, total=total)


@shop_bp.route("/orders")
@login_required
def orders():
    """Displays a list of the user's past orders."""
    from flask import g

    orders_list = Order.query.filter_by(user_id=g.current_user.id).order_by(Order.created_at.desc()).all()
    return render_template("shop/orders.html", orders=orders_list)
