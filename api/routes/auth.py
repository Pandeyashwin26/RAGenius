"""
Authentication routes
"""
from fastapi import APIRouter, HTTPException, status, Depends
from pathlib import Path
import yaml
from yaml.loader import SafeLoader

from api.models.requests import UserCreate, UserLogin, TokenResponse
from api.models.responses import SuccessResponse, ErrorResponse
from src.auth import SecurityManager

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
security_manager = SecurityManager()


@router.post("/register", response_model=SuccessResponse, status_code=status.HTTP_201_CREATED)
async def register_user(user: UserCreate):
    """
    Register a new user
    
    Args:
        user: User registration data
        
    Returns:
        Success response with user info
        
    Raises:
        HTTPException: If username already exists or validation fails
    """
    try:
        # Load existing users
        users_config_path = Path('credentials/users_config.yaml')
        users_config_path.parent.mkdir(exist_ok=True)
        
        if users_config_path.exists():
            with open(users_config_path) as f:
                config = yaml.load(f, Loader=SafeLoader)
        else:
            config = {
                'credentials': {'usernames': {}},
                'cookie': {
                    'expiry_days': 30,
                    'key': 'ragenius_auth_cookie',
                    'name': 'ragenius_auth'
                },
                'preauthorized': {'emails': []}
            }
        
        # Check if username exists
        if user.username in config['credentials']['usernames']:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already exists"
            )
        
        # Hash password
        hashed_password = security_manager.hash_password(user.password)
        
        # Add user
        config['credentials']['usernames'][user.username] = {
            'name': user.name,
            'password': hashed_password,
            'email': user.email
        }
        
        # Save config
        with open(users_config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
        
        return SuccessResponse(
            message="User registered successfully",
            data={
                "username": user.username,
                "email": user.email,
                "name": user.name
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )


@router.post("/login", response_model=TokenResponse)
async def login_user(credentials: UserLogin):
    """
    Login user and get JWT token
    
    Args:
        credentials: User login credentials
        
    Returns:
        JWT token and user info
        
    Raises:
        HTTPException: If credentials are invalid
    """
    try:
        # Load users
        users_config_path = Path('credentials/users_config.yaml')
        
        if not users_config_path.exists():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        with open(users_config_path) as f:
            config = yaml.load(f, Loader=SafeLoader)
        
        # Check if user exists
        user_data = config['credentials']['usernames'].get(credentials.username)
        
        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Verify password
        if not security_manager.verify_password(
            credentials.password,
            user_data['password']
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Generate JWT token
        token = security_manager.generate_jwt_token(
            credentials.username,
            additional_data={
                'name': user_data.get('name', ''),
                'email': user_data.get('email', '')
            }
        )
        
        return TokenResponse(
            access_token=token,
            username=credentials.username
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )


@router.post("/logout", response_model=SuccessResponse)
async def logout_user():
    """
    Logout user (client should delete token)
    
    Returns:
        Success response
    """
    return SuccessResponse(
        message="Logged out successfully. Please delete your token on the client side."
    )
