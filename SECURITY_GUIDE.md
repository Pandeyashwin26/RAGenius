# 🔒 RAGenius Secure - Authentication & Security Guide

## Overview

RAGenius Secure is a production-ready version of RAGenius with enterprise-grade authentication and security features. This guide explains all security features and how to use them.

## 🛡️ Security Features

### 1. **User Authentication**
- **Bcrypt Password Hashing**: All passwords are hashed with bcrypt (industry standard)
- **Secure Login/Registration**: Streamlit Authenticator integration
- **Session Management**: Cookie-based sessions with configurable expiry

### 2. **JWT Token Management**
- **Token-Based Auth**: JSON Web Tokens for API authentication
- **24-Hour Expiry**: Configurable token expiration
- **Secure Secret Key**: Cryptographically generated secret keys

### 3. **Input Validation & Sanitization**
- **XSS Prevention**: HTML tag removal from user inputs
- **Length Limits**: Maximum 1000 characters per query
- **Pydantic Validation**: Strong typing and validation on all inputs

### 4. **Rate Limiting**
- **Per-User Limits**: 30 API calls per minute per user
- **Automatic Enforcement**: Built-in rate limiter with retry logic
- **Fair Usage**: Prevents API abuse

### 5. **File Upload Security**
- **Type Validation**: Only PDF and DOCX files allowed
- **Size Limits**: 10MB maximum file size
- **Filename Sanitization**: Path traversal prevention
- **Safe Storage**: User-specific isolated storage

### 6. **User Data Isolation**
- **Private Workspaces**: Each user has their own data directory
- **Separate FAISS Indices**: No data sharing between users
- **Isolated Uploads**: User documents stored separately

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Install security packages (if not already installed)
pip install streamlit-authenticator PyJWT bcrypt pydantic ratelimit
```

### 2. Configure Environment

The `.env` file already includes secure keys:

```env
# Authentication & Security Configuration
JWT_SECRET_KEY=<generated_secret>
COOKIE_KEY=<generated_secret>
TOKEN_EXPIRY_HOURS=24
RATE_LIMIT_CALLS_PER_MINUTE=30
MAX_FILE_SIZE_MB=10
```

**⚠️ IMPORTANT**: Never commit these keys to version control!

### 3. Run Secure App

```bash
# Run the secure version
streamlit run app_secure.py
```

### 4. Login or Register

**Demo Account (for testing):**
- Username: `demo`
- Password: `Demo123!`

**Or create your own account:**
1. Click "Register New Account"
2. Fill in the registration form
3. Login with your credentials

## 📋 Password Requirements

For security, passwords must meet these criteria:
- ✅ At least 8 characters long
- ✅ At least one uppercase letter (A-Z)
- ✅ At least one lowercase letter (a-z)
- ✅ At least one number (0-9)

**Examples of valid passwords:**
- `SecurePass123!`
- `MyPassword1`
- `Test1234567`

## 🔐 Username Requirements

Usernames must:
- ✅ Be 3-20 characters long
- ✅ Contain only alphanumeric characters and underscores
- ✅ Be unique (not already taken)

**Examples of valid usernames:**
- `john_doe`
- `researcher123`
- `ai_enthusiast`

## 📧 Email Requirements

- ✅ Must be a valid email format
- ✅ Example: `user@example.com`

## 🗂️ User Data Structure

Each user gets their own isolated workspace:

```
user_data/
├── {username}/
│   ├── uploads/          # User's uploaded documents
│   ├── faiss_index.pkl   # User's private FAISS index
│   └── metadata.json     # User's metadata
```

## 🔒 Security Best Practices

### For Users:
1. ✅ Use strong, unique passwords
2. ✅ Don't share your credentials
3. ✅ Logout when done
4. ✅ Only upload trusted documents

### For Developers:
1. ✅ Never commit `.env` file
2. ✅ Rotate JWT secrets regularly
3. ✅ Monitor rate limit violations
4. ✅ Keep dependencies updated
5. ✅ Review security logs

## 📊 User Features

### Private Document Storage
- Your documents are stored separately from other users
- No one else can access your uploaded files
- Your FAISS index is completely isolated

### Rate Limiting
- 30 API calls per minute per user
- Prevents accidental API overuse
- Fair usage for all users

### Session Management
- 30-day cookie expiry (configurable)
- Secure session tokens
- Automatic logout after inactivity

## 🧪 Testing Authentication

Run the authentication tests:

```bash
pytest tests/test_auth.py -v
```

This will test:
- ✅ Password validation
- ✅ Username validation
- ✅ Email validation
- ✅ Password hashing/verification
- ✅ JWT token generation/verification
- ✅ File upload validation
- ✅ Input sanitization
- ✅ Rate limiting

## 🔧 Configuration Options

### `.env` Settings

```env
# Token expiry (hours)
TOKEN_EXPIRY_HOURS=24

# Rate limiting (calls per minute)
RATE_LIMIT_CALLS_PER_MINUTE=30

# File upload limits (MB)
MAX_FILE_SIZE_MB=10
```

### User Config (`credentials/users_config.yaml`)

```yaml
credentials:
  usernames:
    john_doe:
      name: John Doe
      password: <bcrypt_hash>
      email: john@example.com

cookie:
  expiry_days: 30
  key: <cookie_secret>
  name: ragenius_auth
```

## 🐛 Troubleshooting

### "Username/password is incorrect"
- Check your credentials
- Use the demo account to test
- Register a new account if needed

### "Rate limit exceeded"
- Wait 1 minute before trying again
- You're limited to 30 calls per minute

### "Invalid file type"
- Only PDF and DOCX files are supported
- Check file extension

### "File size exceeds limit"
- Maximum file size is 10MB
- Compress or split large files

## 🔄 Migration from Original App

To migrate from `app.py` to `app_secure.py`:

1. **Data Migration**: User data is stored separately, so each user needs to re-upload documents
2. **No Shared Data**: The original FAISS index won't be accessible (by design for security)
3. **New Login Required**: Users must register/login to use the secure app

## 📈 Monitoring & Logs

### User Activity
- Question history per user
- Document upload tracking
- Rate limit violations

### Security Events
- Failed login attempts (via Streamlit Authenticator)
- Invalid file upload attempts
- Rate limit triggers

## 🆘 Support

### Common Issues

**Q: I forgot my password**
A: Currently, password reset is not implemented. Contact admin or create a new account.

**Q: Can I change my username?**
A: Not currently supported. Create a new account if needed.

**Q: How do I delete my account?**
A: Contact admin to remove your entry from `credentials/users_config.yaml`

**Q: Can I share documents with other users?**
A: Not currently - each user has isolated storage for security.

## 🚧 Future Enhancements

Planned security features:
- [ ] Password reset functionality
- [ ] Two-factor authentication (2FA)
- [ ] Account deletion
- [ ] Admin dashboard
- [ ] Security audit logs
- [ ] Document sharing (with permissions)
- [ ] API key management
- [ ] Webhook authentication

## 📝 API Integration

### Using JWT Tokens Programmatically

```python
from src.auth import SecurityManager

# Initialize
manager = SecurityManager()

# Generate token
token = manager.generate_jwt_token("username")

# Verify token
payload = manager.verify_jwt_token(token)
if payload:
    username = payload['username']
```

### Rate Limiting Your API

```python
from src.auth import RateLimiter

@RateLimiter.check_rate_limit("user_id")
def my_api_function():
    # Your code here
    pass
```

## 🔐 Security Checklist

Before deploying to production:

- [ ] Change all default secrets in `.env`
- [ ] Remove demo account from `users_config.yaml`
- [ ] Enable HTTPS (use reverse proxy like nginx)
- [ ] Set up regular backups of user data
- [ ] Configure firewall rules
- [ ] Enable logging and monitoring
- [ ] Review and update dependencies
- [ ] Set appropriate file permissions
- [ ] Test all authentication flows
- [ ] Perform security audit

## 📚 Additional Resources

- [Streamlit Authenticator Docs](https://github.com/mkhorasani/Streamlit-Authenticator)
- [PyJWT Documentation](https://pyjwt.readthedocs.io/)
- [Bcrypt Guide](https://github.com/pyca/bcrypt/)
- [Pydantic Validation](https://docs.pydantic.dev/)
- [OWASP Security Guidelines](https://owasp.org/)

## 🎯 Summary

RAGenius Secure provides:
- ✅ Enterprise-grade authentication
- ✅ User isolation and privacy
- ✅ Input validation and sanitization
- ✅ Rate limiting and abuse prevention
- ✅ Secure file handling
- ✅ Production-ready security

**Ready to use securely with confidence!** 🚀🔒
