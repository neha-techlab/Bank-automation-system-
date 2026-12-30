import os
from app import create_app

app = create_app(os.environ.get('FLASK_CONFIG', 'default'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'True').lower() in ['true', '1']
    print(f" * Apex Cloud Bank Core Server starting on http://127.0.0.1:{port}")
    print(" * Ready for Customers, Bank Employees, and Administrators.")
    app.run(host='127.0.0.1', port=port, debug=debug)
