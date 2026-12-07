import os
import uvicorn

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    print(f"Starting Uvicorn wrapper on port {port}...")
    uvicorn.run("api:app", host="0.0.0.0", port=port)
