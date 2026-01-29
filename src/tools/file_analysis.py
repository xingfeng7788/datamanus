import logging
import pandas as pd
import io
import os
import glob
from typing import Annotated, Optional
from langchain_core.tools import tool
from .decorators import log_io

logger = logging.getLogger(__name__)

ASSETS_DIR = "assets"
UPLOADS_DIR = os.path.join(ASSETS_DIR, "uploads")


def _resolve_path(file_path: str) -> str:
    """Helper to resolve file path safely."""
    # If path starts with assets/, it's relative to root.
    # If just filename, look in assets/uploads.
    if os.path.exists(file_path):
        return file_path

    # Try prefixing with uploads dir if it looks like a filename
    if "/" not in file_path and "\\" not in file_path:
        test_path = os.path.join(UPLOADS_DIR, file_path)
        if os.path.exists(test_path):
            return test_path

    # Try as relative to root
    if not os.path.isabs(file_path):
        if os.path.exists(file_path):
            return file_path

    return file_path


@tool
@log_io
def list_files(
        extension: Annotated[Optional[str], "Optional filter by file extension (e.g., '.csv', '.xlsx')."] = None
) -> str:
    """
    Lists all files in the 'assets/uploads' directory. 
    Useful for finding available data files to analyze.
    """
    try:
        if not os.path.exists(UPLOADS_DIR):
            return "No uploads directory found."

        files = []
        for f in os.listdir(UPLOADS_DIR):
            full_path = os.path.join(UPLOADS_DIR, f)
            if os.path.isfile(full_path):
                if extension:
                    if not f.lower().endswith(extension.lower()):
                        continue
                files.append(f)

        if not files:
            return "No files found in uploads directory."

        return "### Available Files:\n" + "\n".join([f"- {f}" for f in sorted(files)])

    except Exception as e:
        return f"Error listing files: {e}"


@tool
@log_io
def inspect_file(
        file_path: Annotated[str, "The relative path to the file to inspect (e.g. 'assets/uploads/data.csv')."],
        include_stats: Annotated[
            bool, "Whether to include detailed statistics (describe) of the data. Default is True."] = True,
        full_data: Annotated[bool, "Whether to return the full data instead of just a sample. Default is False."] = False
) -> str:
    """
    Inspects a data file (CSV or Excel) and returns its structure (columns, types, sample data).
    Also provides statistical summary if include_stats is True.
    If full_data is True, it returns all rows in the file.
    """
    try:
        real_path = _resolve_path(file_path)
        if not os.path.exists(real_path):
            return f"Error: File not found at {file_path}"

        ext = os.path.splitext(real_path)[1].lower()

        if ext == '.csv':
            try:
                # Attempt to read with utf-8 first
                df = pd.read_csv(real_path)
            except UnicodeDecodeError:
                # Fallback to gbk for common Chinese encodings
                df = pd.read_csv(real_path, encoding='gbk')
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(real_path)
        else:
            return f"Error: Unsupported file type '{ext}'. Only .csv and .xlsx/.xls are supported for analysis. Use 'read_file_content' for text files."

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

        if include_stats:
            buffer.write("\n#### Statistical Summary:\n")
            # Select numeric columns for describe
            numeric_desc = df.describe().to_markdown()
            buffer.write(numeric_desc)
            buffer.write("\n")

            # For non-numeric columns, maybe show top unique values?
            # object_cols = df.select_dtypes(include=['object', 'category']).columns
            # if len(object_cols) > 0:
            #     buffer.write("\n#### Categorical Summary (Top 3):\n")
            #     for col in object_cols:
            #         buffer.write(f"- **{col}**: {df[col].value_counts().head(3).to_dict()}")

        if full_data:
            buffer.write("\n#### Full Data:\n")
            buffer.write(df.to_markdown(index=False))
        else:
            buffer.write("\n#### Sample Data (Head 5):\n")
            buffer.write(df.head(5).to_markdown(index=False))

        return buffer.getvalue()

    except Exception as e:
        logger.error(f"File inspection failed: {e}")
        return f"Error inspecting file: {e}"
