import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from app import create_app

if __name__ == '__main__':
    app = create_app()
    
    # Run Flask app
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    print(f"""
    ╔══════════════════════════════════════════════════════════╗
    ║   Secure Digital Evidence Management System              ║
    ║   Backend API Server                                     ║
    ╚══════════════════════════════════════════════════════════╝
    
    Starting server on: http://localhost:{port}
    Environment: {os.getenv('FLASK_ENV', 'development')}
    Debug Mode: {debug}
    """)
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug
    )
