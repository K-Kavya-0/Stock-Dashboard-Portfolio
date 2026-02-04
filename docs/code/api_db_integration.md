# 🔌 API & Database Integration Guide

This document explains exactly how **FastAPI** (the API) and **SQLAlchemy** (the Database ORM) work together to save and retrieve your data.

## 🗺️ Integration Architecture

We use a pattern called **"Dependency Injection"**. This ensures that every time the API needs the database, a fresh connection is opened and then safely closed.

```mermaid
sequenceDiagram
    participant Browser as Browser (Frontend)
    participant API as FastAPI (main.py)
    participant Dep as get_db (database.py)
    participant DB as SQLite (finwiz.db)

    Browser->>API: Request (e.g., Get Portfolio)
    API->>Dep: Request Database Session
    Dep->>DB: Open Connection
    DB-->>Dep: Session Object
    Dep-->>API: Yield Session
    API->>DB: Query Data (SQL)
    DB-->>API: Results
    API->>Browser: HTTP JSON Response
    API->>Dep: Request Finished
    Dep->>DB: Close Connection
```

## 🛠️ The Technical "Glue"

### 1. The Session Generator (`database.py`)
The `get_db` function is the gatekeeper. It uses the `yield` keyword, which is a Python feature that allows the function to "pause" while the API uses the database, and then "resume" to close the connection automatically.

```python
def get_db():
    db = SessionLocal() # Open
    try:
        yield db       # Hand over to API
    finally:
        db.close()     # Close No matter what
```

### 2. The Dependency Injection (`main.py`)
In our API routes, we ask for the database as a "dependent" parameter. FastAPI is smart enough to see this and call `get_db` for us.

```python
@app.get("/portfolio")
async def get_portfolio(db: Session = Depends(get_db)):
    # 'db' is now ready to use for queries
    items = db.query(Portfolio).all()
    return items
```

## 📝 Example Flow: Adding a Stock
1. **Frontend**: Sends a POST request with the symbol and quantity.
2. **FastAPI**: Receives the data and validates it using the `PortfolioAdd` schema.
3. **Database**: The API creates a new `Portfolio` object and tells the `db` session to `add()` and `commit()` it.
4. **Result**: The stock is now permanently saved in `finwiz.db`.

---
*FinWiz: Secure & Scalable Data Integration*
