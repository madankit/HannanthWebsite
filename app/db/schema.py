from sqlalchemy import (
    MetaData, Table, Column, BigInteger, String, Date, DateTime, Enum,
    ForeignKey, Integer, DECIMAL, Index, UniqueConstraint
)
from datetime import datetime

metadata = MetaData()

# Roles / Users / OTP
roles = Table(
    "roles",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("role_code", String(50), unique=True, nullable=False),
    Column("name", String(100), nullable=False),
)


users = Table(
    "users", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("role_id", BigInteger, ForeignKey("roles.id"), nullable=False),
    Column("full_name", String(150), nullable=False),
    Column("phone_e164", String(20), nullable=False),
    Column("email", String(200)),
    Index("uk_users_phone", "phone_e164", unique=True),
    Index("uk_users_email", "email", unique=True),
)

otp_logins = Table(
    "otp_logins", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("user_id", BigInteger, ForeignKey("users.id")),
    Column("phone_e164", String(20), nullable=False),
    Column("otp_code", String(10), nullable=False),
    Column("device_id", String(100)),
    Column("created_at", DateTime, nullable=False, default=datetime.utcnow),
    Column("expires_at", DateTime, nullable=False),
    Column("verified_at", DateTime),
    Index("ix_otp_phone", "phone_e164"),
    Index("ix_otp_user", "user_id"),
)

# Staff + Client minimal domain tables
parties = Table(
    "parties", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("company_name", String(200), nullable=False),
    Column("gst_number", String(50)),
    Column("address", String(300)),
    Column("contact_number", String(30)),
)

staff_members = Table(
    "staff_members", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("party_id", BigInteger, ForeignKey("parties.id"), nullable=False),
    Column("name", String(150)),
    Column("mobile_number", String(30), nullable=False),
    UniqueConstraint("party_id", "mobile_number", name="uk_staff_party_mobile"),
)

loads = Table(
    "loads", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("party_id", BigInteger, ForeignKey("parties.id"), nullable=False),
    Column("date", Date),
    Column("truck_number", String(50), nullable=False),
    Column("driver_number", String(30)),
    Column("transport_name", String(200)),
    Column("purchase_from", String(200)),
    Column("sales_to", String(200)),
    Index("ix_loads_truck", "truck_number"),
)

rates = Table(
    "rates", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("party_id", BigInteger, ForeignKey("parties.id"), nullable=False),
    Column("purchase_rate", DECIMAL(12,2)),
    Column("sales_rate", DECIMAL(12,2)),
)

status_updates = Table(
    "status_updates", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("load_id", BigInteger, ForeignKey("loads.id"), nullable=False),
    Column("status_text", String(50), nullable=False),
    Column("other_update_text", String(500)),
)

weight_details = Table(
    "weight_details", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("load_id", BigInteger, ForeignKey("loads.id"), nullable=False),
    Column("gross_weight", DECIMAL(10,3)),
    Column("drums", Integer),
    Column("net_weight", DECIMAL(10,3)),
    Column("weight_slip_link", String(500)),
    UniqueConstraint("load_id", name="uk_weight_load"),
)

paybill_updates = Table(
    "paybill_updates", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("party_id", BigInteger, ForeignKey("parties.id"), nullable=False),
    Column("load_id", BigInteger, ForeignKey("loads.id")),
    Column("update_type", Enum("Update Invoice", "Payment Update")),
    Column("payment_type", Enum("Received", "Sent")),
)

release_status = Table(
    "release_status", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("load_id", BigInteger, ForeignKey("loads.id"), nullable=False),
    Column("release_done", Integer, nullable=False, default=0),
    UniqueConstraint("load_id", name="uk_release_load"),
)

documents = Table(
    "documents", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("party_id", BigInteger, ForeignKey("parties.id"), nullable=False),
    Column("load_id", BigInteger, ForeignKey("loads.id")),
    Column("type", Enum("Weight Slip", "Invoice", "Other Download"), nullable=False),
    Column("link", String(500), nullable=False),
)
