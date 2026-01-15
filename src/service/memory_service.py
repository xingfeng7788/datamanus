import logging
import json
import asyncio
from typing import List, Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage
from sqlalchemy.orm import Session

from src.database import SessionLocal
from src.models.user import User
from src.agents.llm import basic_llm
from src.utils.graphiti_utils import get_memory_graphiti_client
from src.utils.datetime_utils import get_cst_now
from libs.graphiti_core.nodes import EpisodeType

logger = logging.getLogger(__name__)

async def _generate_user_profile(text: str) -> Dict[str, Any]:
    prompt = f"""
    Analyze the following chat history between a user and an AI.
    Extract key information about the User to build a User Persona. 
    # Notes
    Maintain the same language as the user
    
    Return a JSON object with:
    1. "tags": A list of short strings (keywords) representing user interests, profession, style, or technical stack. (Max 5 tags)
    2. "summary": A concise paragraph describing the user's preferences, background, or goals based on this conversation.

    Chat History:
    {text[:3000]}
    
    JSON Output:
   
    """
    
    try:
        response = await basic_llm.ainvoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        # Clean markdown json blocks if present
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].strip()
            
        return json.loads(content)
    except Exception as e:
        logger.error(f"LLM profiling error: {e}")
        return {"tags": [], "summary": ""}

async def _refine_summary(old_summary: str, new_insight: str) -> str:
    prompt = f"""
    Update the user's profile summary by incorporating new insights.
    # Notes
    Maintain the same language as the user
    Old Summary:
    {old_summary}
    
    New Insights from latest chat:
    {new_insight}
    
    Create a merged, coherent summary (max 200 words). Maintain important facts.
    """
    try:
        response = await basic_llm.ainvoke([HumanMessage(content=prompt)])
        return response.content.strip()
    except:
        return old_summary + "\n" + new_insight

async def process_user_memory(user_id: int, chat_history: List[Dict[str, Any]]):
    """
    Analyzes chat history to update user profile (summary, tags) 
    and ingests the episode into the memory graph.
    """
    logger.info(f"Starting memory processing for user {user_id}")
    
    # 1. Prepare text for analysis
    text_history = ""
    for msg in chat_history:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        if isinstance(content, list):
            # Extract text parts
            content_str = " ".join([item.get("text", "") for item in content if item.get("type") == "text"])
            text_history += f"{role}: {content_str}\n"
        else:
            text_history += f"{role}: {content}\n"
    
    if not text_history.strip():
        logger.warning("Empty chat history, skipping memory processing")
        return

    # 2. Profile User (Summary + Tags)
    try:
        profile = await _generate_user_profile(text_history)
        
        # 3. Update SQL Database
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                # Merge tags
                current_tags = user.tags if user.tags else []
                new_tags = profile.get("tags", [])
                if not isinstance(current_tags, list): current_tags = []
                
                # Simple merge: unique tags
                merged_tags = list(set(current_tags + new_tags))
                
                user.tags = merged_tags
                
                old_summary = user.summary or ""
                new_insight = profile.get("summary", "")
                
                # Refine summary with LLM if old exists
                if old_summary and new_insight:
                    final_summary = await _refine_summary(old_summary, new_insight)
                else:
                    final_summary = old_summary or new_insight
                
                user.summary = final_summary
                db.commit()
                logger.info(f"Updated user {user_id} profile: tags={len(merged_tags)}")
        except Exception as e:
            logger.error(f"Failed to update user DB: {e}")
            db.rollback()
        finally:
            db.close()

    except Exception as e:
        logger.error(f"Profiling failed: {e}")

    # 4. Ingest into Graphiti (Memory Graph)
    try:
        graphiti = get_memory_graphiti_client()
        if graphiti:
            group_id = f"user_{user_id}"
            await graphiti.add_episode(
                name=f"Chat {get_cst_now().isoformat()}",
                episode_body=text_history,
                source=EpisodeType.text,
                source_description="User Chat Session",
                group_id=group_id,
                reference_time=get_cst_now()
            )
            await graphiti.close()
            logger.info(f"Ingested episode for user {user_id} into memory graph")
    except Exception as e:
        logger.error(f"Graphiti ingestion failed: {e}")

async def retrieve_user_memories(user_id: int, query: str) -> str:
    """
    Retrieves relevant memories for the user based on the query.
    """
    try:
        graphiti = get_memory_graphiti_client()
        if not graphiti: return ""
        
        group_id = f"user_{user_id}"
        # Search relevant episodes/facts
        results = await graphiti.search(query, group_ids=[group_id])
        await graphiti.close()
        
        if not results: return ""
        
        # Format results
        memory_text = "\n".join([f"- {edge.fact}" for edge in results])
        return memory_text
    except Exception as e:
        logger.error(f"Memory retrieval failed: {e}")
        return ""
