from sqlmodel import Session, select, create_engine
from models import Session as SessionModel

engine = create_engine("sqlite:///database.db")
with Session(engine) as session:
    statement = select(SessionModel).order_by(SessionModel.id.desc()).limit(1)
    result = session.exec(statement).first()
    if result:
        print(f"LATEST_SESSION_ID={result.id}")
    else:
        print("NO_SESSION")
