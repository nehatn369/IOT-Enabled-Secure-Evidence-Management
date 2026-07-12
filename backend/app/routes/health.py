from flask import Blueprint

health_bp = Blueprint('health', __name__)


@health_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return {
        'status': 'healthy',
        'message': 'Evidence Management System API is running'
    }, 200


@health_bp.route('/api/version', methods=['GET'])
def version():
    """API version endpoint"""
    return {
        'version': '1.0.0',
        'name': 'Secure Digital Evidence Management System',
        'environment': 'development'
    }, 200
