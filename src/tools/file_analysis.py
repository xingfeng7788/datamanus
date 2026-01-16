import logging
import pandas as pd
import io
import os
from typing import Annotated
from langchain_core.tools import tool
from .decorators import log_io

logger = logging.getLogger(__name__)

# Ensure this matches your project's structure.
# If files are uploaded to "assets/uploads", we need to read from there.
ASSETS_DIR = "assets"

@tool
@log_io
def inspect_file(
    file_path: Annotated[str, "The relative path to the file to inspect (e.g. 'assets/uploads/data.csv')."]) -> str:
    """
    Inspects a data file (CSV or Excel) and returns its structure (columns, types, sample data) 
    so you can plan how to analyze it.
    """
    try:
        # Sanitize path to prevent traversal (basic)
        # Assuming the system passes paths like 'assets/uploads/...' 
        # We need to resolve it relative to the project root or assets dir.
        
        # If path starts with assets/, it's relative to root.
        # If just filename, look in assets/uploads.
        
        real_path = file_path
        if not os.path.exists(real_path):
             # Try prefixing
             test_path = os.path.join(ASSETS_DIR, "uploads", os.path.basename(file_path))
             if os.path.exists(test_path):
                 real_path = test_path
             else:
                 # Check if it was already an absolute path or relative to root
                 if not os.path.exists(real_path):
                     return f"Error: File not found at {file_path}"

        ext = os.path.splitext(real_path)[1].lower()
        
        if ext == '.csv':
            df = pd.read_csv(real_path)
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(real_path)
        else:
            return f"Error: Unsupported file type '{ext}'. Only .csv and .xlsx/.xls are supported for analysis."

        # Generate summary
        buffer = io.StringIO()
        buffer.write(f"### File Inspection: {os.path.basename(real_path)}\n\n")
        buffer.write(f"- **Rows:** {len(df)}\n")
        buffer.write(f"- **Columns:** {len(df.columns)}\n\n")
        
        buffer.write("#### Column Info:\n")
        for col in df.columns:
            dtype = df[col].dtype
            null_count = df[col].isnull().sum()
            buffer.write(f"- `{col}` ({dtype}): {null_count} nulls\n")
            
        buffer.write("\n#### Sample Data (Head):\n")
        buffer.write(df.head(5).to_markdown(index=False))
        
        return buffer.getvalue()

    except Exception as e:
        logger.error(f"File inspection failed: {e}")
        return f"Error inspecting file: {e}"
