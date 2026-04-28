from datetime import datetime

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash


db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="guard")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def is_admin(self) -> bool:
        return self.role == "admin"

    def is_guard(self) -> bool:
        return self.role == "guard"

    def __repr__(self) -> str:
        return f"<User {self.username}>"


class Employee(db.Model):
    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(255), nullable=False)
    position = db.Column(db.String(255), nullable=False)
    department = db.Column(db.String(255), nullable=False)
    employee_code = db.Column(db.String(100), unique=True, nullable=False)
    photo_filename = db.Column(db.String(255), nullable=True)
    qr_token = db.Column(db.String(255), unique=True, nullable=True)
    qr_filename = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    access_rights = db.relationship(
        "AccessRight",
        back_populates="employee",
        cascade="all, delete-orphan",
        lazy=True
    )

    event_logs = db.relationship(
        "EventLog",
        back_populates="employee",
        cascade="all, delete-orphan",
        lazy=True
    )

    def __repr__(self) -> str:
        return f"<Employee {self.full_name}>"


class Room(db.Model):
    __tablename__ = "rooms"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    room_code = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    access_rights = db.relationship(
        "AccessRight",
        back_populates="room",
        cascade="all, delete-orphan",
        lazy=True
    )

    event_logs = db.relationship(
        "EventLog",
        back_populates="room",
        cascade="all, delete-orphan",
        lazy=True
    )

    def __repr__(self) -> str:
        return f"<Room {self.name}>"


class AccessRight(db.Model):
    __tablename__ = "access_rights"
    __table_args__ = (
        db.UniqueConstraint("employee_id", "room_id", name="uq_employee_room"),
    )

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=False)
    granted_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    employee = db.relationship("Employee", back_populates="access_rights")
    room = db.relationship("Room", back_populates="access_rights")

    def __repr__(self) -> str:
        return f"<AccessRight employee={self.employee_id} room={self.room_id}>"


class EventLog(db.Model):
    __tablename__ = "event_logs"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=True)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=True)

    event_time = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    event_type = db.Column(db.String(50), nullable=False, default="access_attempt")
    result = db.Column(db.String(20), nullable=False)  # allowed / denied / error
    qr_token = db.Column(db.String(255), nullable=True)
    details = db.Column(db.Text, nullable=True)

    employee = db.relationship("Employee", back_populates="event_logs")
    room = db.relationship("Room", back_populates="event_logs")

    def __repr__(self) -> str:
        return f"<EventLog {self.event_type} {self.result}>"
