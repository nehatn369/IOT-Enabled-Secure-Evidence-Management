import re
from app import db
from app.models import AuditLog
from flask import request
import logging

logger = logging.getLogger(__name__)


def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_password(password):
    """
    Validate password strength
    
    Requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    """
    if len(password) < 8:
        return False, 'Password must be at least 8 characters long'
    
    if not re.search(r'[A-Z]', password):
        return False, 'Password must contain at least one uppercase letter'
    
    if not re.search(r'[a-z]', password):
        return False, 'Password must contain at least one lowercase letter'
    
    if not re.search(r'\d', password):
        return False, 'Password must contain at least one digit'
    
    if not re.search(r'[!@#$%^&*()_+\-=\[\]{};:\'",.<>?/\\|`~]', password):
        return False, 'Password must contain at least one special character'
    
    return True, 'Password is strong'


def allowed_file(filename):
    """Check if file extension is allowed"""
    from flask import current_app
    allowed_extensions = current_app.config.get('ALLOWED_EXTENSIONS', set())
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


def audit_log(user_id=None, evidence_id=None, action=None, action_type=None, 
              details=None, status='success', error_message=None, ip_address=None):
    """
    Create an audit log entry
    
    Args:
        user_id: ID of user performing action
        evidence_id: ID of evidence being acted upon
        action: Action name (e.g., 'upload', 'download')
        action_type: Action type (create, read, update, delete)
        details: Additional details about the action
        status: Action status (success, failure)
        error_message: Error message if action failed
        ip_address: IP address of requester
    """
    try:
        if ip_address is None:
            ip_address = request.remote_addr if request else None
        
        log = AuditLog(
            user_id=user_id,
            evidence_id=evidence_id,
            action=action,
            action_type=action_type,
            details=details,
            status=status,
            error_message=error_message,
            ip_address=ip_address,
            user_agent=request.user_agent.string if request else None
        )
        
        db.session.add(log)
        db.session.commit()
        
        logger.debug(f"Audit log created: {action} - {status}")
    
    except Exception as e:
        logger.error(f"Failed to create audit log: {str(e)}")


def get_audit_logs(user_id=None, evidence_id=None, action=None, limit=100):
    """
    Retrieve audit logs
    
    Args:
        user_id: Filter by user ID
        evidence_id: Filter by evidence ID
        action: Filter by action name
        limit: Maximum number of logs to return
    
    Returns:
        list: List of audit log dictionaries
    """
    try:
        query = AuditLog.query
        
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        if evidence_id:
            query = query.filter_by(evidence_id=evidence_id)
        
        if action:
            query = query.filter_by(action=action)
        
        logs = query.order_by(AuditLog.created_at.desc()).limit(limit).all()
        
        return [log.to_dict() for log in logs]
    
    except Exception as e:
        logger.error(f"Failed to retrieve audit logs: {str(e)}")
        return []


def get_user_statistics(user_id):
    """Get statistics for a user"""
    from app.models import Evidence
    from datetime import datetime, timedelta
    
    try:
        # Total evidence uploaded
        total_evidence = Evidence.query.filter_by(user_id=user_id).count()
        
        # Evidence uploaded today
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_evidence = Evidence.query.filter(
            Evidence.user_id == user_id,
            Evidence.created_at >= today_start
        ).count()
        
        # Total data uploaded
        total_size = db.session.query(db.func.sum(Evidence.file_size)).filter(
            Evidence.user_id == user_id
        ).scalar() or 0
        
        # Evidence by type
        type_stats = db.session.query(
            Evidence.evidence_type,
            db.func.count(Evidence.id)
        ).filter(Evidence.user_id == user_id).group_by(Evidence.evidence_type).all()
        
        return {
            'total_evidence': total_evidence,
            'today_evidence': today_evidence,
            'total_size_bytes': total_size,
            'total_size_gb': round(total_size / (1024**3), 2),
            'evidence_by_type': {et[0]: et[1] for et in type_stats}
        }
    
    except Exception as e:
        logger.error(f"Failed to get user statistics: {str(e)}")
        return {}
