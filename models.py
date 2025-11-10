# ============================================================
# models.py — OwlExchange
# ============================================================
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

# ============================================================
# DATABASE INITIALIZATION
# ============================================================
db = SQLAlchemy()


# ============================================================
# USERS
# ============================================================
class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    firstname = db.Column(db.String(255), nullable=False)
    lastname = db.Column(db.String(255), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=True)  # Made nullable for Auth0 users
    auth0_id = db.Column(db.String(255), unique=True, nullable=True)  # Auth0 user ID
    role = db.Column(
        db.Enum("Guest", "Buyer", "Seller", "Admin", name="users_role_enum"),
        default="Buyer",
        nullable=False
    )
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    require_password_change = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)

    # Relationships
    items = db.relationship("Item", back_populates="owner", cascade="all, delete-orphan")
    likes = db.relationship("Like", back_populates="user", cascade="all, delete-orphan")

    complaints_reported = db.relationship(
        "Complaint",
        back_populates="reporter",
        cascade="all, delete-orphan",
        foreign_keys="Complaint.reporter_id"
    )

    complaints_received = db.relationship(
        "Complaint",
        foreign_keys="Complaint.target_user_id",
        cascade="all, delete-orphan"
    )

    admin_logs = db.relationship("AdminLog", back_populates="admin", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


# ============================================================
# ITEMS
# ============================================================
class Item(db.Model):
    __tablename__ = "items"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(100), nullable=True)

    # ✅ Updated ENUMs to match MySQL
    item_condition = db.Column(
        db.Enum("Brand New", "Lightly Used", "Heavily Used", name="items_item_condition_enum"),
        default="Lightly Used",
        nullable=False
    )
    listing_type = db.Column(
        db.Enum("Sale", "Exchange", "Donation", name="items_listing_type_enum"),
        default="Sale",
        nullable=False
    )

    price = db.Column(db.Numeric(10, 2), default=0.00)
    status = db.Column(
        db.Enum("Pending", "Active", "Removed", "Sold", "Exchanged", "Donated", "Rejected", name="items_status_enum"),
        default="Active"
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    image_filename = db.Column(db.String(300), nullable=True)

    # Relationships
    owner = db.relationship("User", back_populates="items")
    likes = db.relationship("Like", back_populates="item", cascade="all, delete-orphan")
    complaints = db.relationship("Complaint", back_populates="target_item", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Item {self.name} ({self.status})>"


# ============================================================
# LIKES
# ============================================================
class Like(db.Model):
    __tablename__ = "likes"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("items.id", ondelete="CASCADE"), primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    user = db.relationship("User", back_populates="likes")
    item = db.relationship("Item", back_populates="likes")

    def __repr__(self):
        return f"<Like user={self.user_id}, item={self.item_id}>"


# ============================================================
# COMPLAINTS
# ============================================================
class Complaint(db.Model):
    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    target_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    target_item_id = db.Column(db.Integer, db.ForeignKey("items.id"), nullable=True)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(
        db.Enum("Pending", "Reviewed", "Resolved", name="complaints_status_enum"),
        default="Pending"
    )
    response = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    reporter = db.relationship(
        "User",
        foreign_keys=[reporter_id],
        back_populates="complaints_reported"
    )
    target_user = db.relationship(
        "User",
        foreign_keys=[target_user_id],
        back_populates="complaints_received"
    )
    target_item = db.relationship("Item", back_populates="complaints")

    def __repr__(self):
        return f"<Complaint #{self.id} ({self.status})>"


# ============================================================
# ADMIN LOGS
# ============================================================
class AdminLog(db.Model):
    __tablename__ = "admin_logs"

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action_type = db.Column(db.String(100), nullable=False)
    target_table = db.Column(db.String(50), nullable=True)
    target_id = db.Column(db.Integer, nullable=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    admin = db.relationship("User", back_populates="admin_logs")

    def __repr__(self):
        return f"<AdminLog {self.action_type} (Admin {self.admin_id})>"
    
# ============================================================
# PURCHASES
# ============================================================

class Purchase(db.Model):
    __tablename__ = 'purchases'

    item_id = db.Column(db.Integer, db.ForeignKey('items.id'), primary_key=True, nullable=False)
    purchaser_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True, nullable=False)
    purchased_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    item = db.relationship('Item', backref=db.backref('purchases', lazy=True, cascade='all, delete-orphan'))
    purchaser = db.relationship('User', backref=db.backref('purchases', lazy=True))

    def __repr__(self):
        return f"<Purchase item_id={self.item_id} purchaser_id={self.purchaser_id} purchased_at={self.purchased_at}>"

