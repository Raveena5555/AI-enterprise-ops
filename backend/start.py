"""
Start the backend server.
Usage: python start.py

The database tables and sample data are set up by main.py when the server
starts, so this script only launches uvicorn.
"""
import sys
import os

# Add backend directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    print(" AI Enterprise Operations Agent - Backend")
    print("=" * 50)
    print(" Starting FastAPI server on http://localhost:8000")
    print(" API Docs available at http://localhost:8000/docs")
    print("=" * 50)

    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()
