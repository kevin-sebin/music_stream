from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.models.users import users


def test_password_account_can_be_created_without_google_id():
    engine = create_engine("sqlite://")
    users.__table__.create(engine)

    with Session(engine) as session:
        account = users(
            google_id=None,
            password_hash="hashed-password",
            email="listener@example.test",
            name="Listener",
        )
        session.add(account)
        session.commit()

        assert account.uid is not None
        assert account.google_id is None
        assert account.password_hash == "hashed-password"

    engine.dispose()
