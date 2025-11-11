"""
Tests for authentication and security module
"""
import pytest
from pathlib import Path
import time
import jwt
from datetime import datetime, timedelta
from pydantic import ValidationError

from src.auth import (
    SecurityManager,
    UserCredentials,
    QueryInput,
    RateLimiter,
    get_user_data_directory,
    get_user_index_path,
    get_user_uploads_directory
)


class TestUserCredentials:
    """Test UserCredentials validation"""
    
    def test_valid_credentials(self):
        """Test valid user credentials"""
        creds = UserCredentials(
            username="john_doe",
            password="SecurePass123!",
            email="john@example.com",
            name="John Doe"
        )
        assert creds.username == "john_doe"
        assert creds.password == "SecurePass123!"
        assert creds.email == "john@example.com"
    
    def test_invalid_username_too_short(self):
        """Test username validation - too short"""
        with pytest.raises(ValidationError) as exc_info:
            UserCredentials(
                username="ab",
                password="SecurePass123!",
                email="test@example.com"
            )
        assert "String should have at least 3 characters" in str(exc_info.value)
    
    def test_invalid_username_special_chars(self):
        """Test username validation - invalid characters"""
        with pytest.raises(ValidationError) as exc_info:
            UserCredentials(
                username="user@name!",
                password="SecurePass123!",
                email="test@example.com"
            )
        assert "Username can only contain" in str(exc_info.value)
    
    def test_invalid_password_no_uppercase(self):
        """Test password validation - missing uppercase"""
        with pytest.raises(ValidationError) as exc_info:
            UserCredentials(
                username="testuser",
                password="securepass123!",
                email="test@example.com"
            )
        assert "uppercase letter" in str(exc_info.value)
    
    def test_invalid_password_no_number(self):
        """Test password validation - missing number"""
        with pytest.raises(ValidationError) as exc_info:
            UserCredentials(
                username="testuser",
                password="SecurePass!",
                email="test@example.com"
            )
        assert "number" in str(exc_info.value)
    
    def test_invalid_password_too_short(self):
        """Test password validation - too short"""
        with pytest.raises(ValidationError) as exc_info:
            UserCredentials(
                username="testuser",
                password="Pass1!",
                email="test@example.com"
            )
        assert "at least 8 characters" in str(exc_info.value)
    
    def test_invalid_email(self):
        """Test email validation"""
        with pytest.raises(ValidationError) as exc_info:
            UserCredentials(
                username="testuser",
                password="SecurePass123!",
                email="invalid-email"
            )
        assert "Invalid email format" in str(exc_info.value)


class TestQueryInput:
    """Test QueryInput validation and sanitization"""
    
    def test_valid_query(self):
        """Test valid query input"""
        query = QueryInput(question="What is machine learning?")
        assert query.question == "What is machine learning?"
    
    def test_sanitize_html_tags(self):
        """Test HTML tag sanitization"""
        query = QueryInput(question="What is <script>alert('xss')</script> machine learning?")
        assert "<script>" not in query.question
        assert "</script>" not in query.question
    
    def test_empty_question(self):
        """Test empty question validation"""
        with pytest.raises(ValidationError) as exc_info:
            QueryInput(question="")
        assert "Question cannot be empty" in str(exc_info.value)
    
    def test_whitespace_only_question(self):
        """Test whitespace-only question"""
        with pytest.raises(ValidationError) as exc_info:
            QueryInput(question="   ")
        assert "Question cannot be empty" in str(exc_info.value)
    
    def test_question_too_long(self):
        """Test question length limit"""
        long_question = "a" * 1001
        with pytest.raises(ValidationError) as exc_info:
            QueryInput(question=long_question)
        assert "at most 1000 characters" in str(exc_info.value)


class TestSecurityManager:
    """Test SecurityManager functionality"""
    
    def test_password_hashing(self):
        """Test password hashing"""
        manager = SecurityManager()
        password = "TestPassword123!"
        hashed = manager.hash_password(password)
        
        # Hash should be different from original
        assert hashed != password
        # Hash should start with bcrypt identifier
        assert hashed.startswith('$2b$')
    
    def test_password_verification_correct(self):
        """Test password verification with correct password"""
        manager = SecurityManager()
        password = "TestPassword123!"
        hashed = manager.hash_password(password)
        
        assert manager.verify_password(password, hashed) is True
    
    def test_password_verification_incorrect(self):
        """Test password verification with wrong password"""
        manager = SecurityManager()
        password = "TestPassword123!"
        wrong_password = "WrongPassword123!"
        hashed = manager.hash_password(password)
        
        assert manager.verify_password(wrong_password, hashed) is False
    
    def test_jwt_generation(self):
        """Test JWT token generation"""
        manager = SecurityManager()
        username = "testuser"
        
        token = manager.generate_jwt_token(username)
        
        # Token should be a string
        assert isinstance(token, str)
        # Should have 3 parts (header.payload.signature)
        assert len(token.split('.')) == 3
    
    def test_jwt_verification_valid(self):
        """Test JWT token verification with valid token"""
        manager = SecurityManager()
        username = "testuser"
        
        token = manager.generate_jwt_token(username)
        payload = manager.verify_jwt_token(token)
        
        assert payload is not None
        assert payload['username'] == username
        assert 'exp' in payload
    
    def test_jwt_verification_invalid(self):
        """Test JWT token verification with invalid token"""
        manager = SecurityManager()
        
        invalid_token = "invalid.token.here"
        payload = manager.verify_jwt_token(invalid_token)
        
        assert payload is None
    
    def test_jwt_verification_expired(self):
        """Test JWT token verification with expired token"""
        manager = SecurityManager()
        username = "testuser"
        
        # Create token that expires immediately
        payload = {
            'username': username,
            'exp': datetime.utcnow() - timedelta(hours=1)  # Expired 1 hour ago
        }
        expired_token = jwt.encode(payload, manager.secret_key, algorithm='HS256')
        
        result = manager.verify_jwt_token(expired_token)
        assert result is None
    
    def test_sanitize_filename_safe(self):
        """Test filename sanitization with safe filename"""
        manager = SecurityManager()
        filename = "document.pdf"
        
        sanitized = manager.sanitize_filename(filename)
        assert sanitized == "document.pdf"
    
    def test_sanitize_filename_path_traversal(self):
        """Test filename sanitization removes path traversal"""
        manager = SecurityManager()
        filename = "../../../etc/passwd"
        
        sanitized = manager.sanitize_filename(filename)
        # Should only keep the filename
        assert sanitized == "passwd"
        assert ".." not in sanitized
    
    def test_sanitize_filename_special_chars(self):
        """Test filename sanitization removes special characters"""
        manager = SecurityManager()
        filename = "doc<script>alert()</script>.pdf"
        
        sanitized = manager.sanitize_filename(filename)
        # Should remove dangerous characters
        assert "<" not in sanitized
        assert ">" not in sanitized
        assert "script" in sanitized  # Safe text remains
    
    def test_validate_file_upload_valid_pdf(self):
        """Test file upload validation with valid PDF"""
        manager = SecurityManager()
        
        is_valid, message = manager.validate_file_upload(
            "document.pdf",
            5 * 1024 * 1024  # 5MB
        )
        
        assert is_valid is True
        assert message == "File is valid"
    
    def test_validate_file_upload_valid_docx(self):
        """Test file upload validation with valid DOCX"""
        manager = SecurityManager()
        
        is_valid, message = manager.validate_file_upload(
            "document.docx",
            3 * 1024 * 1024  # 3MB
        )
        
        assert is_valid is True
        assert message == "File is valid"
    
    def test_validate_file_upload_invalid_extension(self):
        """Test file upload validation with invalid extension"""
        manager = SecurityManager()
        
        is_valid, message = manager.validate_file_upload(
            "malware.exe",
            1 * 1024 * 1024  # 1MB
        )
        
        assert is_valid is False
        assert "Invalid file type" in message
    
    def test_validate_file_upload_too_large(self):
        """Test file upload validation with file too large"""
        manager = SecurityManager()
        
        is_valid, message = manager.validate_file_upload(
            "large_document.pdf",
            15 * 1024 * 1024,  # 15MB
            max_size_mb=10
        )
        
        assert is_valid is False
        assert "File size exceeds" in message


class TestUserDirectoryHelpers:
    """Test user-specific directory helper functions"""
    
    def test_get_user_data_directory(self):
        """Test user data directory creation"""
        username = "testuser"
        user_dir = get_user_data_directory(username)
        
        assert user_dir.exists()
        assert user_dir.is_dir()
        assert str(user_dir).endswith(f"user_data{Path('/').as_posix()}testuser")
    
    def test_get_user_index_path(self):
        """Test user index path generation"""
        username = "testuser"
        index_path = get_user_index_path(username)
        
        assert str(index_path).endswith("faiss_index.pkl")
        assert "testuser" in str(index_path)
    
    def test_get_user_uploads_directory(self):
        """Test user uploads directory creation"""
        username = "testuser"
        uploads_dir = get_user_uploads_directory(username)
        
        assert uploads_dir.exists()
        assert uploads_dir.is_dir()
        assert "uploads" in str(uploads_dir)
        assert "testuser" in str(uploads_dir)


class TestRateLimiter:
    """Test rate limiting functionality"""
    
    def test_rate_limiter_message(self):
        """Test rate limit message generation"""
        message = RateLimiter.get_rate_limit_message()
        
        assert "Rate limit exceeded" in message
        assert str(RateLimiter.CALLS_PER_MINUTE) in message
    
    def test_rate_limiter_check_within_limit(self):
        """Test rate limiter check within limit"""
        user_id = "testuser_rate_1"
        
        # Should not raise exception
        try:
            RateLimiter.check_rate_limit(user_id)
            assert True
        except Exception:
            pytest.fail("Rate limiter raised exception within limit")
    
    def test_rate_limiter_check_different_users(self):
        """Test rate limiter with different users"""
        user1 = "user1"
        user2 = "user2"
        
        # Both users should be able to make calls independently
        try:
            RateLimiter.check_rate_limit(user1)
            RateLimiter.check_rate_limit(user2)
            assert True
        except Exception:
            pytest.fail("Rate limiter failed for different users")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
