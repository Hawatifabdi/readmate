import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Development server only. Use a production server for deployment.
    # The debugger can run code on your computer, so it is off unless you set FLASK_DEBUG=1.
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
