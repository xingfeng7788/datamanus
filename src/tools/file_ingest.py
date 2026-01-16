import logging
import os
import json
import asyncio
from typing import List, Tuple, Optional
import pandas as pd
from langchain_core.tools import tool
from src.utils.graphiti_utils import get_graphiti_client
from src.utils.datetime_utils import get_cst_now
from src.tools.decorators import log_io
from libs.graphiti_core.nodes import EpisodeType

logger = logging.getLogger(__name__)

def _read_file(abs_path: str, ext: str, filename: str) -> Tuple[Optional[str], EpisodeType, Optional[str]]:
    """
    Synchronous helper to read file content.
    Returns: (content, source_type, error_message)
    """
    content = None
    source_type = EpisodeType.text
    error = None

    try:
        # Text / Markdown
        if ext in ['.txt', '.md', '.markdown']:
            with open(abs_path, 'r', encoding='utf-8') as f:
                content = f.read()
        
        # CSV
        elif ext == '.csv':
            df = pd.read_csv(abs_path)
            content = df.to_json(orient='records')
            source_type = EpisodeType.json
        
        # Excel
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(abs_path)
            content = df.to_json(orient='records')
            source_type = EpisodeType.json
        
        # PDF (Basic extraction)
        elif ext == '.pdf':
            try:
                import pypdf
                reader = pypdf.PdfReader(abs_path)
                text_content = []
                for page in reader.pages:
                    text_content.append(page.extract_text())
                content = "\n".join(text_content)
            except ImportError:
                error = f"PDF support missing (pypdf not installed) for {filename}"
            except Exception as e:
                error = f"Failed to read PDF {filename}: {str(e)}"
        else:
            error = f"Unsupported file type: {filename}"
            
    except Exception as e:
        error = f"Error reading {filename}: {str(e)}"

    return content, source_type, error

@tool
@log_io
async def ingest_files_tool(file_paths: List[str], group_id: str):
    """
    Ingest files (Text, Markdown, CSV, Excel, PDF) into the Knowledge Graph using Graphiti.
    """
    graphiti = get_graphiti_client()
    if graphiti is None:
        return "Error: Could not initialize Graphiti client."

    results = []

    for file_path in file_paths:
        try:
            abs_path = os.path.abspath(file_path)
            if not os.path.exists(abs_path):
                results.append(f"File not found: {file_path}")
                continue
            
            filename = os.path.basename(abs_path)
            ext = os.path.splitext(filename)[1].lower()
            description = f"File: {filename}"

            # Run blocking file read in a separate thread
            content, source_type, error = await asyncio.to_thread(_read_file, abs_path, ext, filename)

            if error:
                results.append(error)
                continue

            if content:
                await graphiti.add_episode(
                    name=filename,
                    episode_body=content,
                    source=source_type,
                    source_description=description,
                    reference_time=get_cst_now(),
                    group_id=group_id
                )
                results.append(f"Successfully ingested {filename}")
                # Rate limit safety
                await asyncio.sleep(0.5)

        except Exception as e:
            logger.error(f"Error ingesting {file_path}: {e}")
            results.append(f"Error ingesting {file_path}: {str(e)}")

    await graphiti.close()
    return "\n".join(results)