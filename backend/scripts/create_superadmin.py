from getpass import getpass

from email_validator import (
    validate_email,
    EmailNotValidError,
)
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import SessionLocal
from app.models.user import User
from app.core.enums import UserRole
from app.core.security import hash_password


def create_superadmin():
    with SessionLocal() as db:

        existing_superadmin = db.scalar(
            select(User).where(
                User.role == UserRole.SUPERADMIN
            )
        )

        if existing_superadmin:
            print("Superadmin already exists.")
            return

        full_name = input("Enter full name: ").strip()
        email = input("Enter email: ").strip().lower()
        phone = input("Enter phone (optional): ").strip()

        if not full_name or len(full_name) > 150:
            print("Enter a valid full name.")
            return

        if len(phone) > 20:
            print("Phone number is too long.")
            return

        try:
            email = validate_email(
                email,
                check_deliverability=False
            ).normalized.lower()

        except EmailNotValidError:
            print("Invalid email address.")
            return

        if len(email) > 255:
            print("Email address is too long.")
            return

        existing_user = db.scalar(
            select(User).where(User.email == email)
        )

        if existing_user:
            print("Email is already registered.")
            return

        password = getpass("Enter password: ")
        confirm_password = getpass("Confirm password: ")

        if len(password) < 7:
            print("Password must be at least 12 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        superadmin = User(
            full_name=full_name,
            email=email,
            phone=phone or None,
            hashed_password=hash_password(password),
            role=UserRole.SUPERADMIN,
            is_active=True,
        )

        try:
            db.add(superadmin)
            db.commit()
            db.refresh(superadmin)

            print("\nSuperadmin created successfully!")
            print(f"ID: {superadmin.id}")
            print(f"Name: {superadmin.full_name}")
            print(f"Email: {superadmin.email}")
            print(f"Role: {superadmin.role.value}")

        except SQLAlchemyError:
            db.rollback()
            print("Failed to create superadmin.")


if __name__ == "__main__":
    create_superadmin()