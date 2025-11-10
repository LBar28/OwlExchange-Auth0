from flask import Flask, request, render_template, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Item, Complaint, AdminLog, Like, Purchase
from config import DevelopmentConfig
from werkzeug.utils import secure_filename
from sqlalchemy import func, desc, asc
import os
from datetime import datetime
from authlib.integrations.flask_client import OAuth
from urllib.parse import quote_plus, urlencode
import requests

# ============================================================
# APP CONFIGURATION
# ============================================================
app = Flask(__name__, template_folder="templates")
app.config.from_object(DevelopmentConfig)
db.init_app(app)

# Initialize database tables (with error handling)
with app.app_context():
    try:
        db.create_all()
        print("[OK] Database connection successful")
    except Exception as e:
        print(f"[WARNING] Database connection failed: {e}")
        print("[INFO] App will start but database features may not work")
        print("[INFO] Please check your MySQL credentials in .env file")

# ============================================================
# LOGIN MANAGER CONFIGURATION
# ============================================================
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "/auth"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ============================================================
# AUTH0 CONFIGURATION
# ============================================================
oauth = OAuth(app)
auth0 = oauth.register(
    'auth0',
    client_id=app.config['AUTH0_CLIENT_ID'],
    client_secret=app.config['AUTH0_CLIENT_SECRET'],
    client_kwargs={
        'scope': 'openid profile email',
    },
    server_metadata_url=f'https://{app.config["AUTH0_DOMAIN"]}/.well-known/openid-configuration'
)

# ============================================================
# MAIN ROUTES
# ============================================================
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/auth", methods=["GET"])
def auth():
    """Auth page - shows Auth0 login button"""
    return render_template("auth.html")

# ============================================================
# AUTH0 LOGIN
# ============================================================
@app.route("/login")
def login():
    """Redirect to Auth0 login"""
    return auth0.authorize_redirect(
        redirect_uri=app.config['AUTH0_CALLBACK_URL']
    )

# ============================================================
# AUTH0 CALLBACK
# ============================================================
@app.route("/callback")
def callback():
    """Handle Auth0 callback"""
    try:
        token = auth0.authorize_access_token()
        session['user'] = token
        
        # Get user info from Auth0
        userinfo_response = requests.get(
            f'https://{app.config["AUTH0_DOMAIN"]}/userinfo',
            headers={'Authorization': f'Bearer {token["access_token"]}'}
        )
        userinfo = userinfo_response.json()
        
        # Extract user information
        auth0_id = userinfo.get('sub')
        email = userinfo.get('email')
        name = userinfo.get('name', '')
        given_name = userinfo.get('given_name', '')
        family_name = userinfo.get('family_name', '')
        
        # Split name if given_name/family_name not available
        if not given_name and not family_name and name:
            name_parts = name.split(' ', 1)
            given_name = name_parts[0] if name_parts else ''
            family_name = name_parts[1] if len(name_parts) > 1 else ''
        
        firstname = given_name or 'User'
        lastname = family_name or ''
        username = email or auth0_id
        
        # Check if user exists by auth0_id or email
        user = User.query.filter_by(auth0_id=auth0_id).first()
        if not user:
            user = User.query.filter_by(email=email).first()
        
        # Create new user if doesn't exist
        if not user:
            # Default role is Buyer, can be changed later
            user = User(
                firstname=firstname,
                lastname=lastname,
                username=username,
                email=email,
                auth0_id=auth0_id,
                password=None,  # No password for Auth0 users
                role="Buyer"
            )
            db.session.add(user)
            db.session.commit()
        else:
            # Update auth0_id if user exists but doesn't have it
            if not user.auth0_id:
                user.auth0_id = auth0_id
                db.session.commit()
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        # Log in the user
        login_user(user)
        
        # Role-based redirect
        role = user.role.lower()
        if role == "admin":
            return redirect(url_for("admin_dashboard"))
        elif role == "seller":
            return redirect(url_for("seller_dashboard"))
        elif role == "buyer":
            return redirect(url_for("buyer_dashboard"))
        else:
            return redirect(url_for("index"))
            
    except Exception as e:
        flash(f"Authentication error: {str(e)}", "error")
        return redirect(url_for("auth"))

# ============================================================
# LIKE ITEM (Buyer + Seller “interest” workflow)
# ============================================================
@app.route("/like/<int:item_id>", methods=["POST"])
@login_required
def like_item(item_id):
    if current_user.role.lower() not in ["buyer", "seller"]:
        return ("Forbidden", 403)

    item = Item.query.get_or_404(item_id)
    existing_like = Like.query.filter_by(user_id=current_user.id, item_id=item.id).first()

    if existing_like:
        db.session.delete(existing_like)
    else:
        db.session.add(Like(user_id=current_user.id, item_id=item.id))

    db.session.commit()
    return ("", 204)

# ============================================================
# ADMIN DASHBOARD
# ============================================================
@app.route("/admin_dashboard")
@login_required
def admin_dashboard():
    if current_user.role.lower() != "admin":
        flash("Access denied: Admins only.", "error")
        return redirect(url_for("index"))

    users = User.query.all()
    items = Item.query.join(User, Item.owner_id == User.id).add_columns(
        Item.id, Item.name, Item.description, Item.item_condition,
        Item.listing_type, Item.price,
        User.firstname.label("owner_firstname"),
        User.lastname.label("owner_lastname")
    ).all()

    return render_template("admin_dashboard.html", users=users, items=items, user=current_user)

# ============================================================
# DELETE USERS / ITEMS (AJAX endpoints for Admin)
# ============================================================
@app.route("/admin/delete_user/<int:user_id>", methods=["DELETE"])
@login_required
def delete_user(user_id):
    if current_user.role.lower() != "admin":
        return jsonify({"error": "Access denied"}), 403

    user = User.query.get_or_404(user_id)
    if user.role.lower() == "admin":
        return jsonify({"error": "Cannot delete another admin"}), 400

    Item.query.filter_by(owner_id=user_id).delete()
    Like.query.filter_by(user_id=user_id).delete()
    Complaint.query.filter_by(reporter_id=user_id).delete()

    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": f"User {user.username} deleted successfully."}), 200


@app.route("/admin/delete_item/<int:item_id>", methods=["DELETE"])
@login_required
def delete_item(item_id):
    if current_user.role.lower() != "admin":
        return jsonify({"error": "Access denied"}), 403

    item = Item.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": f"Item {item.name} deleted successfully."}), 200

# ============================================================
# SELLER DASHBOARD (Modular with seller_tabs/)
# ============================================================
@app.route("/seller_dashboard")
@login_required
def seller_dashboard():
    # Access control
    if current_user.role.lower() not in ["seller", "admin"]:
        flash("Access denied: Sellers or Admins only.", "error")
        return redirect(url_for("index"))

    # Seller’s own listings
    seller_items = Item.query.filter_by(owner_id=current_user.id).all()

    # Add like counts for each item
    items_with_likes = [
        (item, Like.query.filter_by(item_id=item.id).count()) for item in seller_items
    ]

    # Sold items (seller perspective)
    sold_items = (
        Purchase.query
        .join(Item)
        .join(User, Purchase.purchaser_id == User.id)
        .filter(Item.owner_id == current_user.id, Item.status.ilike("sold"))
        .order_by(Purchase.purchased_at.desc())
        .all()
    )

    # Pending purchase requests from buyers (seller perspective)
    pending_purchases = (
        Purchase.query
        .join(Item)
        .join(User, Purchase.purchaser_id == User.id)
        .filter(Item.owner_id == current_user.id, Item.status.ilike("pending"))
        .order_by(Purchase.purchased_at.desc())
        .all()
    )

    # --- 🟡 BUYER TOOLS DATA (Seller acting as Buyer) ---

    # Purchases still pending (as a buyer)
    buyer_pending_requests = (
        Purchase.query
        .join(Item)
        .filter(Purchase.purchaser_id == current_user.id, Item.status.ilike("pending"))
        .all()
    )

    # Completed purchases (as a buyer)
    buyer_purchased_items = (
        Purchase.query
        .join(Item)
        .filter(Purchase.purchaser_id == current_user.id, Item.status.ilike("sold"))
        .all()
    )

    # Liked items (as a buyer)
    buyer_liked_items = (
        Item.query
        .join(Like, Item.id == Like.item_id)
        .filter(Like.user_id == current_user.id)
        .all()
    )

    # Render combined dashboard
    return render_template(
        "seller-dashboard.html",
        user=current_user,
        items=items_with_likes,
        sold_items=sold_items,
        pending_purchases=pending_purchases,
        buyer_pending_requests=buyer_pending_requests,
        buyer_purchased_items=buyer_purchased_items,
        buyer_liked_items=buyer_liked_items,  # ✅ ensures likes appear in Buyer Tools tab
    )


# ============================================================
# CANCEL PURCHASE REQUEST
# ============================================================
@app.route("/cancel_purchase/<int:item_id>/<int:purchaser_id>", methods=["POST"])
@login_required
def cancel_purchase(item_id, purchaser_id):
    purchase = Purchase.query.filter_by(item_id=item_id, purchaser_id=purchaser_id).first_or_404()
    item = Item.query.get(purchase.item_id)

    db.session.delete(purchase)
    db.session.commit()

    # If no other purchase requests remain for this item, reset its status
    remaining = Purchase.query.filter_by(item_id=item.id).count()
    if remaining == 0 and item.status.lower() == "pending":
        item.status = "Active"
        db.session.commit()

    flash("Purchase request canceled successfully.", "success")
    return redirect(url_for("seller_dashboard"))

# ============================================================
# MARK ITEM AS SOLD
# ============================================================
@app.route("/mark_sold/<int:item_id>/<int:purchaser_id>", methods=["POST"])
@login_required
def mark_sold(item_id, purchaser_id):
    item = Item.query.get_or_404(item_id)

    # Ensure current user owns the item
    if item.owner_id != current_user.id:
        flash("You are not authorized to update this item.", "error")
        return redirect(url_for("seller_dashboard"))

    # Update status to sold
    item.status = "Sold"

    # Delete all purchase requests for this item except the chosen purchaser
    Purchase.query.filter(
        Purchase.item_id == item.id,
        Purchase.purchaser_id != purchaser_id
    ).delete()

    db.session.commit()

    flash("Item marked as sold and other purchase requests removed.", "success")
    return redirect(url_for("seller_dashboard"))

# ============================================================
# BUYER DASHBOARD
# ============================================================
@app.route("/buyer_dashboard")
@login_required
def buyer_dashboard():
    if current_user.role.lower() not in ["buyer","seller","admin"]:
        flash("Access denied: Buyers Dashboard.", "error")
        return redirect(url_for("index"))
    
    """ # Pending purchase requests for current user
    pending_requests = (
        Purchase.query
        .join(Item)
        .filter(Purchase.purchaser_id == current_user.id, Item.status == "Pending")
        .all()
    ) """

    # Pending purchase requests
    pending_requests = (
        Purchase.query
        .join(Item)
        .filter(Purchase.purchaser_id == current_user.id, Item.status.ilike("pending"))
        .all()
    )

    # Purchases that are sold
    purchased_items = (
        Purchase.query
        .join(Item)
        .filter(Purchase.purchaser_id == current_user.id, Item.status == "Sold")
        .all()
    )

    liked_items = (
        Item.query.join(Like, Item.id == Like.item_id)
        .filter(Like.user_id == current_user.id)
        .all()
    )

    return render_template(
        "buyer-dashboard.html",
        user=current_user,
        liked_items=liked_items,
        pending_requests=pending_requests,
        purchased_items=purchased_items
    )

@app.route("/buyer_cancel_purchase/<int:item_id>", methods=["POST"])
@login_required
def buyer_cancel_purchase(item_id):
    # For composite primary key, filter by item_id and purchaser_id
    purchase = Purchase.query.filter_by(item_id=item_id, purchaser_id=current_user.id).first_or_404()

    item = purchase.item
    db.session.delete(purchase)
    db.session.commit()

    # If no other pending requests remain, reset item status to Active
    remaining_requests = Purchase.query.filter_by(item_id=item.id).count()
    if remaining_requests == 0 and item.status.lower() == "pending":
        item.status = "Active"
        db.session.commit()

    flash("Pending purchase request canceled.", "success")
    return redirect(url_for("buyer_dashboard"))

# ============================================================
# ITEM UPLOAD (Admins + Sellers)
# ============================================================
@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload_item():
    if current_user.role.lower() not in ["admin", "seller"]:
        flash("Permission denied: Seller or Admin required.", "error")
        return redirect(url_for("browse"))

    if request.method == "POST":
        name = request.form.get("name")
        price = request.form.get("price")
        description = request.form.get("description")
        item_condition = request.form.get("item_condition")
        listing_type = request.form.get("listing_type")
        category = request.form.get("category")
        image = request.files.get("image")

        filename = None
        if image and image.filename:
            filename = secure_filename(image.filename)
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            base, ext = os.path.splitext(filename)
            counter = 1
            while os.path.exists(save_path):
                filename = f"{base}_{counter}{ext}"
                save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                counter += 1
            image.save(save_path)

        new_item = Item(
            name=name,
            price=price,
            description=description,
            item_condition=item_condition,
            listing_type=listing_type,
            category=category,
            owner_id=current_user.id,
            image_filename=filename
        )
        db.session.add(new_item)
        db.session.commit()
        return redirect(url_for("seller_dashboard"))

    return render_template("item_upload.html")

# ============================================================
# ITEM Update (Admins + Sellers)
# ============================================================

@app.route("/item_update/<int:item_id>", methods=["GET", "POST"])
@login_required
def item_update(item_id):
    item = Item.query.get_or_404(item_id)

    if current_user.role.lower() not in ["seller", "admin"] or current_user.id != item.owner_id:
        flash("Permission denied: Only the item owner can update this item.", "error")
        return redirect(url_for("item_detail", item_id=item_id))

    if request.method == "POST":
        item.name = request.form.get("name")
        item.price = request.form.get("price")
        item.description = request.form.get("description")
        item.item_condition = request.form.get("item_condition")
        item.listing_type = request.form.get("listing_type")
        item.category = request.form.get("category")

        # Update status - system use only, no user access
        # status = request.form.get("status")
        # if status in ["Pending", "Active", "Removed", "Sold", "Exchanged", "Donated", "Rejected"]:
        #    item.status = status

        image = request.files.get("image")
        if image and image.filename:
            from werkzeug.utils import secure_filename
            filename = secure_filename(image.filename)
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            base, ext = os.path.splitext(filename)
            counter = 1
            while os.path.exists(save_path):
                filename = f"{base}_{counter}{ext}"
                save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                counter += 1
            image.save(save_path)
            item.image_filename = filename

        db.session.commit()
        flash("Item updated successfully!", "success")
        return redirect(url_for("item_detail", item_id=item.id))

    return render_template("item_update.html", item=item)

# ============================================================
# ITEM Purchase
# ============================================================

@app.route('/buy/<int:item_id>', methods=['POST'])
@login_required
def buy_item(item_id):
    item = Item.query.get_or_404(item_id)

    # Prevent sellers from buying their own items
    if current_user.id == item.owner_id:
        flash("You cannot buy your own item.", "warning")
        return redirect(url_for('item_detail', item_id=item_id))

    # Prevent duplicate purchases
    existing_purchase = Purchase.query.filter_by(item_id=item.id, purchaser_id=current_user.id).first()
    if existing_purchase:
        flash("You have already purchased this item.", "info")
        return redirect(url_for('item_detail', item_id=item_id))

    # Mark item as pending
    item.status = "Pending"

    # Create purchase record
    purchase = Purchase(item_id=item.id, purchaser_id=current_user.id, purchased_at=datetime.utcnow())
    db.session.add(purchase)
    db.session.commit()

    flash("Purchase initiated! The item status is now Pending.", "success")
    return redirect(url_for('item_detail', item_id=item_id))

# ============================================================
# GENERAL ROUTES
# ============================================================
@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/analytics")
@login_required
def analytics():
    return render_template("analytics.html")

# ============================================================
# UPDATED BROWSE ROUTE (with category & sorting)
# ============================================================
@app.route("/browse")
def browse():
    q = request.args.get("q", "").strip()
    listing_type = request.args.get("type", "").strip()
    category = request.args.get("category", "").strip()
    sort = request.args.get("sort", "").strip()

    query = Item.query.filter(Item.status == "Active")

    # search keyword
    if q:
        query = query.filter(
            (Item.name.ilike(f"%{q}%")) |
            (Item.category.ilike(f"%{q}%")) |
            (Item.listing_type.ilike(f"%{q}%"))
        )

    # listing type (sale, exchange, donate)
    if listing_type:
        query = query.filter(Item.listing_type == listing_type)

    # category filter
    if category:
        query = query.filter(Item.category == category)

    # sorting
    if sort == "price_desc":
        query = query.order_by(desc(Item.price))
    elif sort == "price_asc":
        query = query.order_by(asc(Item.price))
    elif sort == "newest":
        query = query.order_by(desc(Item.id))
    else:
        query = query.order_by(asc(Item.name))

    items = query.limit(100).all()

    # 🟡 Key Fix: Detect AJAX request
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return render_template("partials/_browse_results.html", items=items, q=q)

    # Normal full-page render
    return render_template("browse.html", items=items, q=q, listing_type=listing_type)

# ============================================================
# ITEM DETAIL PAGE
# ============================================================
@app.route("/item/<int:item_id>")
def item_detail(item_id):
    item = Item.query.get_or_404(item_id)
    is_liked = False
    if current_user.is_authenticated and current_user.role.lower() in ["buyer", "seller"]:
        is_liked = Like.query.filter_by(user_id=current_user.id, item_id=item.id).first() is not None
    return render_template("item_detail.html", item=item, is_liked=is_liked)

# ============================================================
# MISC ROUTES
# ============================================================
@app.route("/cart")
@login_required
def cart():
    return render_template("cart.html")

@app.route("/donate")
@login_required
def donate():
    return render_template("donate.html")

@app.route("/exchange")
@login_required
def exchange():
    return render_template("exchange.html")

@app.route("/sell")
@login_required
def sell():
    return render_template("sell.html")

@app.route("/logout")
@login_required
def logout():
    """Logout and clear Auth0 session"""
    logout_user()
    # Clear Auth0 session
    session.clear()
    
    # Redirect to Auth0 logout
    params = {
        'returnTo': url_for('index', _external=True),
        'client_id': app.config['AUTH0_CLIENT_ID']
    }
    return redirect(f"https://{app.config['AUTH0_DOMAIN']}/v2/logout?{urlencode(params)}")

# ============================================================
# ADMIN SUBPAGES (no charts)
# ============================================================
@app.route("/admin/overview")
@login_required
def admin_overview():
    total_users = User.query.count()
    total_items = Item.query.count()
    open_complaints = Complaint.query.filter_by(status="Pending").count()

    return render_template(
        "admin_tabs/overview.html",
        total_users=total_users,
        total_items=total_items,
        open_complaints=open_complaints
    )

@app.route("/admin/users")
@login_required
def admin_users():
    users = User.query.all()
    return render_template("admin_tabs/users.html", users=users)

@app.route("/admin/items")
@login_required
def admin_items():
    items = Item.query.all()
    return render_template("admin_tabs/items.html", items=items)

@app.route("/admin/complaints")
@login_required
def admin_complaints():
    complaints = Complaint.query.order_by(Complaint.created_at.desc()).all()
    return render_template("admin_tabs/complaints.html", complaints=complaints)

@app.route("/admin/logs")
@login_required
def admin_logs():
    logs = AdminLog.query.order_by(AdminLog.created_at.desc()).limit(20).all()
    return render_template("admin_tabs/logs.html", logs=logs)

    sold_items = (
        Purchase.query
        .join(Item)
        .join(User, Purchase.purchaser_id == User.id)
        .filter(Item.owner_id == current_user.id, Item.status.ilike("sold"))
        .all()
    )

    pending_purchases = (
        Purchase.query
        .join(Item)
        .join(User, Purchase.purchaser_id == User.id)
        .filter(Item.owner_id == current_user.id, Item.status.ilike("pending"))
        .all()
    )

# ============================================================
# RUN APP
# ============================================================
if __name__ == "__main__":
    app.run(debug=True)
