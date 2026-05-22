from app.core.security import create_access_token, hash_password, verify_password


class AuthService:
    # Demo user store; replace with persistent user table in production.
    demo_username = "flor"
    demo_role = "admin"
    demo_password_hash = hash_password("flor123")

    def login(self, username: str, password: str) -> str | None:
        if username != self.demo_username:
            return None
        if not verify_password(password, self.demo_password_hash):
            return None
        return create_access_token(subject=username, role=self.demo_role)


auth_service = AuthService()
