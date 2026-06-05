import sys
import uvicorn
import os

def print_help():
    print("Intelligent Route Planner Using Graph Algorithms")
    print("=================================================")
    print("Usage:")
    print("  python main.py         -> Start the FastAPI REST API Web Server")
    print("  python main.py --cli   -> Start the Interactive Terminal CLI Menu")
    print("  python main.py --help  -> Show this help message")

if __name__ == "__main__":
    # Ensure data is generated
    csv_path = os.path.join("data", "roads.csv")
    if not os.path.exists(csv_path):
        print("[*] Dataset not found. Generating roads.csv grid dataset...")
        from data_builder import write_grid
        write_grid()
        
    args = sys.argv[1:]
    
    if "--cli" in args:
        from src.cli_menu import run_cli
        run_cli()
    elif "--help" in args or "-h" in args:
        print_help()
    else:
        print("[*] Starting FastAPI web server on http://localhost:8000")
        print("[*] Access the API docs at http://localhost:8000/docs")
        # Run backend server
        uvicorn.run("src.app:app", host="0.0.0.0", port=8000, reload=True)
