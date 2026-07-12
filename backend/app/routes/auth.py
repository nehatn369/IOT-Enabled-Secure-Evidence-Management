from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app import db
from app.models import User
from app.utils import audit_log, validate_email, validate_password
import logging

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register new user"""
    data = request.get_json()
    
    if not data:
        return {'error': 'No data provided'}, 400
    
    # Validate required fields
    required_fields = ['username', 'email', 'password', 'first_name', 'last_name']
    for field in required_fields:
        if field not in data or not data[field]:
            return {'error': f'Missing required field: {field}'}, 400
    
    # Validate email format
    if not validate_email(data['email']):
        return {'error': 'Invalid email format'}, 400
    
    # Validate password strength
    password_valid, password_error = validate_password(data['password'])
    if not password_valid:
        return {'error': password_error}, 400
    
    # Check if user exists
    if User.query.filter_by(username=data['username']).first():
        return {'error': 'Username already exists'}, 409
    
    if User.query.filter_by(email=data['email']).first():
        return {'error': 'Email already exists'}, 409
    
    try:
        # Create new user
        user = User(
            username=data['username'],
            email=data['email'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            role=data.get('role', 'viewer')
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        # Audit log
        audit_log(
            user_id=user.id,
            action='register',
            action_type='create',
            status='success',
            ip_address=request.remote_addr
        )
        
        logger.info(f"User registered: {user.username}")
        
        return {
            'message': 'User registered successfully',
            'user': user.to_dict()
        }, 201
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Registration error: {str(e)}")
        return {'error': 'Registration failed'}, 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """User login"""
    data = request.get_json()
    
    if not data:
        return {'error': 'No data provided'}, 400
    
    if 'username' not in data or 'password' not in data:
        return {'error': 'Username and password required'}, 400
    
    try:
        user = User.query.filter_by(username=data['username']).first()
        
        if not user or not user.check_password(data['password']):
            audit_log(
                action='login',
                action_type='read',
                status='failure',
                error_message='Invalid credentials',
                ip_address=request.remote_addr
            )
            return {'error': 'Invalid username or password'}, 401
        
        if not user.is_active:
            return {'error': 'User account is inactive'}, 403
        
        # Generate JWT token
        access_token = create_access_token(identity=user.id)
        
        audit_log(
            user_id=user.id,
            action='login',
            action_type='read',
            status='success',
            ip_address=request.remote_addr
        )
        
        logger.info(f"User logged in: {user.username}")
        
        return {
            'message': 'Login successful',
            'access_token': access_token,
            'user': user.to_dict()
        }, 200
    
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return {'error': 'Login failed'}, 500


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get current user profile"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        return {
            'user': user.to_dict()
        }, 200
    
    except Exception as e:
        logger.error(f"Get profile error: {str(e)}")
        return {'error': 'Failed to get profile'}, 500


@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return {'error': 'User not found'}, 404
    
    data = request.get_json()
    
    try:
        # Update allowed fields
        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']
        if 'email' in data:
            if data['email'] != user.email:
                if User.query.filter_by(email=data['email']).first():
                    return {'error': 'Email already in use'}, 409
                user.email = data['email']
        
        db.session.commit()
        
        audit_log(
            user_id=user_id,
            action='profile_update',
            action_type='update',
            status='success'
        )
        
        return {
            'message': 'Profile updated successfully',
            'user': user.to_dict()
        }, 200
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Update profile error: {str(e)}")
        return {'error': 'Failed to update profile'}, 500


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return {'error': 'User not found'}, 404
    
    data = request.get_json()
    
    if not data or 'old_password' not in data or 'new_password' not in data:
        return {'error': 'Old password and new password required'}, 400
    
    try:
        if not user.check_password(data['old_password']):
            return {'error': 'Old password is incorrect'}, 401
        
        password_valid, password_error = validate_password(data['new_password'])
        if not password_valid:
            return {'error': password_error}, 400
        
        user.set_password(data['new_password'])
        db.session.commit()
        
        audit_log(
            user_id=user_id,
            action='password_change',
            action_type='update',
            status='success'
        )
        
        return {'message': 'Password changed successfully'}, 200
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Change password error: {str(e)}")
        return {'error': 'Failed to change password'}, 500
