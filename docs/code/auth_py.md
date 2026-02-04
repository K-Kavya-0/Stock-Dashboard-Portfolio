# 🔐 auth.py Documentation

The `auth.py` module manages secure user sessions and password safety using modern industry standards.

## 🔑 Key Features

### 1. Password Hashing (`bcrypt`)
- **`get_password_hash(password)`**: Instead of saving your actual password, we "hash" it using the PBKDF2 algorithm. This means even if someone sees the database, they cannot see your real password.
- **`verify_password(plain, hashed)`**: When you log in, we hash your input and compare it to the saved hash.

### 2. JWT Generation (`python-jose`)

```mermaid
sequenceDiagram
    participant User
    participant App
    participant Auth
    User->>App: Submits Login
    App->>Auth: Validates Hash
    Auth-->>App: Valid/Invalid
    App->>Auth: create_access_token()
    Auth-->>User: Returns JWT Token
    Note over User,Auth: Token used for all future requests
```

- **`create_access_token(data)`**: When you log in, FinWiz gives your browser a "JSON Web Token" (JWT).
- **Expiration**: Each token is valid for **30 minutes**. After that, for your safety, the app will ask you to login again.
- **Payload**: The token contains your email address (subject), allowing the backend to know *who* is making each request.

## ⚙️ Configuration
- **`SECRET_KEY`**: A unique string used to sign the tokens. 
- **`ALGORITHM = "HS256"`**: The standard signing algorithm for JWTs.
