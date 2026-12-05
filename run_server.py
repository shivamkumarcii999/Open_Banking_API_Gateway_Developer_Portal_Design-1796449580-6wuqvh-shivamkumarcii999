"""
Meridian Commercial Bank - Open Banking API Gateway & Developer Portal Runner
Starts the production-grade FastAPI server hosting the Gateway, Mock Engine, and Developer Portal.
"""

import uvicorn
import sys

def main():
    print("=" * 70)
    print("  MERIDIAN COMMERCIAL BANK - OPEN BANKING API GATEWAY & PORTAL")
    print("  Project: ZeTheta P01D - Open Banking Architecture & DX Sprint")
    print("=" * 70)
    print("  [+] Gateway Engine:       http://127.0.0.1:8000/v3.1")
    print("  [+] Interactive Portal:   http://127.0.0.1:8000/portal")
    print("  [+] OpenAPI Swagger UI:   http://127.0.0.1:8000/docs")
    print("  [+] OAuth/FAPI Server:    http://127.0.0.1:8000/oauth")
    print("  [+] Health & SLA Metrics: http://127.0.0.1:8000/health")
    print("=" * 70)
    print("  Press Ctrl+C to stop the server.\n")

    uvicorn.run("src.server.main:app", host="127.0.0.1", port=8000, reload=False, log_level="info")

if __name__ == "__main__":
    main()
