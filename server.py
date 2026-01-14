"""
Server script for running the DataManus API.
"""

import logging
import uvicorn
import sys
import os

# Add libs directory to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "libs"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    logger.info("Starting DataManus API server")
    uvicorn.run(
        "src.api.app:app",
        host="0.0.0.0",
        port=8000,
        # reload=True,
        log_level="info",
    )
