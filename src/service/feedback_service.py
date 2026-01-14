import logging
import asyncio
from datetime import datetime, timezone
from src.utils.datetime_utils import get_cst_now
from src.utils.graphiti_utils import get_graphiti_client

logger = logging.getLogger(__name__)

try:
    from libs.graphiti_core.nodes import EpisodeType
except ImportError:
    EpisodeType = None

async def ingest_like_event(message_id: str, question: str, answer: str):
    """
    Ingest a 'liked' Q&A pair into the Knowledge Graph using Graphiti.
    """
    graphiti = get_graphiti_client()
    if not graphiti:
        return {"status": "error", "message": "Graphiti client not available"}

    try:
        if EpisodeType is None:
             return {"status": "error", "message": "graphiti-core not installed"}

        # Construct the episode
        episode_body = f"User Feedback (Like) - Good Q&A Pair:\n\nQuestion:\n{question}\n\nAnswer:\n{answer}"
        
        await graphiti.add_episode(
            name=f'User Like {message_id}',
            episode_body=episode_body,
            source=EpisodeType.text,
            source_description=f"User feedback (Like) on message {message_id}",
            reference_time=get_cst_now(),
        )
        
        return {"status": "success", "message": f"Ingested like for message {message_id}"}
    
    except Exception as e:
        logger.error(f"Failed to ingest like event: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}
    finally:
        await graphiti.close()
