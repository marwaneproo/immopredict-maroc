import argparse
from sqlalchemy import select

from app.core.database import Base, SessionLocal, engine
from app.core.seed import seed_defaults
from app.core.security import hash_password
from app.models import Role, User


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote an ImmoPredict Maroc administrator user.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--name", default="Platform Administrator")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_defaults(db)
        admin_role = db.scalar(select(Role).where(Role.name == "ADMIN"))
        assert admin_role is not None
        email = args.email.lower().strip()
        user = db.scalar(select(User).where(User.email == email))
        if user:
            user.role_id = admin_role.id
            user.hashed_password = hash_password(args.password)
            user.is_active = True
            user.is_verified = True
            print(f"Updated existing user {email} as ADMIN.")
        else:
            user = User(
                email=email,
                hashed_password=hash_password(args.password),
                full_name=args.name,
                role_id=admin_role.id,
                is_active=True,
                is_verified=True,
            )
            db.add(user)
            print(f"Created ADMIN user {email}.")
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
