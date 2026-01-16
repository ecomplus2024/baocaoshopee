from sqlmodel import SQLModel, create_engine
from models import ProductCost

sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

engine = create_engine(sqlite_url)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

if __name__ == "__main__":
    print("Creating ProductCost table...")
    create_db_and_tables()
    print("Done!")
