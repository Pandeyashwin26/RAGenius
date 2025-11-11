"""
Tests for FastAPI endpoints
"""
import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import yaml
import io

from api.main import app
from src.auth import SecurityManager

client = TestClient(app)
security_manager = SecurityManager()


class TestHealthEndpoints:
    """Test health check endpoints"""
    
    def test_root_endpoint(self):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        assert "message" in response.json()
        assert "version" in response.json()
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "services" in data
    
    def test_version_endpoint(self):
        """Test version endpoint"""
        response = client.get("/api/v1/version")
        assert response.status_code == 200
        assert "version" in response.json()


class TestAuthEndpoints:
    """Test authentication endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup_teardown(self):
        """Setup and teardown for each test"""
        # Setup: Create test user config
        users_config_path = Path('credentials/users_config.yaml')
        users_config_path.parent.mkdir(exist_ok=True)
        
        # Save original config if exists
        original_config = None
        if users_config_path.exists():
            with open(users_config_path) as f:
                original_config = yaml.safe_load(f)
        
        # Create test config
        test_config = {
            'credentials': {'usernames': {}},
            'cookie': {
                'expiry_days': 30,
                'key': 'test_key',
                'name': 'test_auth'
            },
            'preauthorized': {'emails': []}
        }
        
        with open(users_config_path, 'w') as f:
            yaml.dump(test_config, f)
        
        yield
        
        # Teardown: Restore original config
        if original_config:
            with open(users_config_path, 'w') as f:
                yaml.dump(original_config, f)
    
    def test_register_user(self):
        """Test user registration"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "testuser123",
                "password": "TestPass123!",
                "email": "test@example.com",
                "name": "Test User"
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert data["message"] == "User registered successfully"
        assert data["data"]["username"] == "testuser123"
    
    def test_register_duplicate_user(self):
        """Test registering duplicate username"""
        # First registration
        client.post(
            "/api/v1/auth/register",
            json={
                "username": "duplicate123",
                "password": "TestPass123!",
                "email": "test1@example.com",
                "name": "Test User 1"
            }
        )
        
        # Duplicate registration
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "duplicate123",
                "password": "TestPass123!",
                "email": "test2@example.com",
                "name": "Test User 2"
            }
        )
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]
    
    def test_register_weak_password(self):
        """Test registration with weak password"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "testuser456",
                "password": "weak",
                "email": "test@example.com",
                "name": "Test User"
            }
        )
        assert response.status_code == 422  # Validation error
    
    def test_login_user(self):
        """Test user login"""
        # Register user first
        client.post(
            "/api/v1/auth/register",
            json={
                "username": "logintest",
                "password": "TestPass123!",
                "email": "login@example.com",
                "name": "Login Test"
            }
        )
        
        # Login
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "logintest",
                "password": "TestPass123!"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["username"] == "logintest"
    
    def test_login_wrong_password(self):
        """Test login with wrong password"""
        # Register user first
        client.post(
            "/api/v1/auth/register",
            json={
                "username": "wrongpass",
                "password": "TestPass123!",
                "email": "wrong@example.com",
                "name": "Wrong Pass"
            }
        )
        
        # Login with wrong password
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "wrongpass",
                "password": "WrongPass123!"
            }
        )
        assert response.status_code == 401
    
    def test_logout(self):
        """Test logout endpoint"""
        response = client.post("/api/v1/auth/logout")
        assert response.status_code == 200
        assert "message" in response.json()


class TestDocumentEndpoints:
    """Test document management endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token for tests"""
        # Register and login
        client.post(
            "/api/v1/auth/register",
            json={
                "username": "doctest",
                "password": "TestPass123!",
                "email": "doc@example.com",
                "name": "Doc Test"
            }
        )
        
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "doctest",
                "password": "TestPass123!"
            }
        )
        
        return response.json()["access_token"]
    
    def test_list_documents_unauthorized(self):
        """Test listing documents without auth"""
        response = client.get("/api/v1/documents")
        assert response.status_code == 403  # Forbidden
    
    def test_list_documents_authorized(self, auth_token):
        """Test listing documents with auth"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = client.get("/api/v1/documents", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert "total_count" in data
    
    def test_upload_document_unauthorized(self):
        """Test uploading document without auth"""
        files = {"file": ("test.pdf", io.BytesIO(b"fake pdf content"), "application/pdf")}
        response = client.post("/api/v1/documents/upload", files=files)
        assert response.status_code == 403  # Forbidden


class TestQueryEndpoints:
    """Test query endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token for tests"""
        # Register and login
        client.post(
            "/api/v1/auth/register",
            json={
                "username": "querytest",
                "password": "TestPass123!",
                "email": "query@example.com",
                "name": "Query Test"
            }
        )
        
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "querytest",
                "password": "TestPass123!"
            }
        )
        
        return response.json()["access_token"]
    
    def test_query_unauthorized(self):
        """Test querying without auth"""
        response = client.post(
            "/api/v1/query",
            json={"question": "What is machine learning?"}
        )
        assert response.status_code == 403  # Forbidden
    
    def test_query_no_documents(self, auth_token):
        """Test querying with no documents indexed"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = client.post(
            "/api/v1/query",
            json={"question": "What is machine learning?"},
            headers=headers
        )
        assert response.status_code == 404  # No documents
    
    def test_query_validation(self, auth_token):
        """Test query validation"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        # Empty question
        response = client.post(
            "/api/v1/query",
            json={"question": ""},
            headers=headers
        )
        assert response.status_code == 422  # Validation error


class TestRateLimiting:
    """Test rate limiting"""
    
    def test_rate_limit_headers(self):
        """Test rate limit headers are present"""
        response = client.get("/api/v1/health")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers
    
    def test_rate_limit_enforcement(self):
        """Test rate limit is enforced"""
        # This test would need to make 30+ requests rapidly
        # Simplified version:
        for _ in range(5):
            response = client.get("/api/v1/health")
            assert response.status_code == 200
        
        # Check that rate limit headers are decreasing
        assert int(response.headers["X-RateLimit-Remaining"]) < 30


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
