import logging
import json
import asyncio
from datetime import datetime, timezone
from typing import List, Dict, Any
from langchain_core.messages import HumanMessage

from src.database import SessionLocal
from src.models.user import User
from src.agents.llm import basic_llm
from src.utils.graphiti_utils import get_memory_graphiti_client
from src.utils.datetime_utils import get_cst_now
from libs.graphiti_core.nodes import EpisodeType
from libs.graphiti_core.search.search_config_recipes import EDGE_HYBRID_SEARCH_RRF

logger = logging.getLogger(__name__)


async def _generate_user_profile(user_name: str, text: str) -> Dict[str, Any]:
    prompt = f"""
    Analyze the following chat history between a user and an AI.
    Extract key information about the User to build a User Persona. 
    # Notes
    Maintain the same language as the user
    The user's name is {user_name}
    
    Return a JSON object with:
    1. "tags": A list of short strings (keywords) representing user interests, profession, style, or technical stack. (Max 5 tags)
    2. "summary": A concise paragraph describing the user's preferences, background, or goals based on this conversation.
    
    Chat History:
    {text}
    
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


async def _refine_summary(user_name: str, old_summary: str, new_insight: str) -> str:
    prompt = f"""
    Update the user's profile summary by incorporating new insights.
    # Notes
    Maintain the same language as the user
    The user's name is {user_name}
    Old Summary:
    {old_summary}
    
    New Insights from latest chat:
    {new_insight}
    
    Create a merged, coherent summary (max 300 words). Maintain important facts.
    """
    try:
        response = await basic_llm.ainvoke([HumanMessage(content=prompt)])
        return response.content.strip()
    except:
        return old_summary + "\n" + new_insight


async def _update_sql_profile(user_id: int, user_name: str, text_history: str):
    """
    Generates profile from text and updates SQL database.
    """
    try:
        # 1. Profile User
        profile = await _generate_user_profile(user_name, text_history)

        # 2. Update SQL Database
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
                    final_summary = await _refine_summary(user_name, old_summary, new_insight)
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
        logger.error(f"Profiling process failed: {e}")


async def _ingest_graph_memory(user_id: int, user_name: str, text_history: str):
    """
    Ingests chat history into Graphiti.
    """
    try:
        graphiti = get_memory_graphiti_client()
        if graphiti:
            group_id = f"user_{user_id}"
            await graphiti.add_episode(
                name=f"{user_name}'s chat on {datetime.now(timezone.utc)}",
                episode_body=text_history,
                source=EpisodeType.text,
                source_description=f"{user_name} Chat Session",
                group_id=group_id,
                reference_time=datetime.now(timezone.utc)
            )
            await graphiti.close()
            logger.info(f"Ingested episode for user {user_id} into memory graph")
    except Exception as e:
        logger.error(f"Graphiti ingestion failed: {e}")


async def process_user_memory(user_id: int, user_name: str, chat_history: List[Dict[str, Any]]):
    """
    Analyzes chat history to update user profile (summary, tags) 
    and ingests the episode into the memory graph.
    Optimized to run tasks in parallel.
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

    # 2. Run independent tasks in parallel
    await asyncio.gather(
        _update_sql_profile(user_id, user_name, text_history),
        _ingest_graph_memory(user_id, user_name, text_history)
    )


async def retrieve_user_memories(
        user_id: int,
        query: str,
        max_results: int = 10,
        decay_rate: float = 0.9,
        decay_period_days: int = 30
) -> str:
    """
    检索用户相关记忆,应用时间衰减算法。

    Args:
        user_id: 用户ID
        query: 查询字符串
        max_results: 返回的最大记忆数量
        decay_rate: 衰减率(每个周期保留的比例)
        decay_period_days: 衰减周期(天)

    Returns:
        格式化的记忆文本
    """
    try:
        graphiti = get_memory_graphiti_client()
        if not graphiti:
            logger.warning(f"Graphiti client unavailable for user {user_id}")
            return ""

        group_id = f"user_{user_id}"

        # 执行混合搜索
        results = await graphiti.search_(
            query,
            group_ids=[group_id],
            config=EDGE_HYBRID_SEARCH_RRF
        )

        if not results.edges:
            logger.info(f"No memories found for user {user_id}, query: {query}")
            return ""

        # 应用记忆衰减并重排序
        scored_edges = _apply_memory_decay(
            results.edges,
            results.edge_reranker_scores,
            decay_rate,
            decay_period_days
        )

        # 选择 top N 记忆
        top_edges = scored_edges[:max_results]

        # 格式化输出
        memory_text = "\n".join([f"- {edge.fact}" for edge, _ in top_edges])

        logger.info(f"Retrieved {len(top_edges)} memories for user {user_id}")
        return memory_text

    except Exception as e:
        logger.error(f"Memory retrieval failed for user {user_id}: {e}", exc_info=True)
        return ""
    finally:
        # 确保连接关闭
        if graphiti:
            await graphiti.close()


def _apply_memory_decay(
        edges: list,
        scores: list,
        decay_rate: float,
        decay_period_days: int
) -> list[tuple]:
    """
    应用时间衰减算法到记忆分数。

    Args:
        edges: 记忆边列表
        scores: 对应的分数列表
        decay_rate: 衰减率
        decay_period_days: 衰减周期

    Returns:
        排序后的 (edge, decayed_score) 元组列表
    """
    # 使用 UTC 时间避免时区问题
    now = datetime.now(timezone.utc)
    scored_edges = []

    # 确保列表长度一致
    count = min(len(edges), len(scores))

    for i in range(count):
        edge = edges[i]
        score = scores[i]

        # 计算衰减因子
        if edge.created_at:
            decay_factor = _calculate_decay_factor(
                edge.created_at,
                now,
                decay_rate,
                decay_period_days
            )
            score *= decay_factor

        scored_edges.append((edge, score))

    # 按衰减后分数降序排序
    scored_edges.sort(key=lambda x: x[1], reverse=True)

    return scored_edges


def _calculate_decay_factor(
        created_at: datetime,
        current_time: datetime,
        decay_rate: float,
        decay_period_days: int
) -> float:
    """
    计算记忆衰减因子。

    Args:
        created_at: 记忆创建时间
        current_time: 当前时间
        decay_rate: 衰减率
        decay_period_days: 衰减周期

    Returns:
        衰减因子 (0.0 到 1.0)
    """
    # 统一时区处理
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=timezone.utc)

    # 计算天数差
    days_diff = (current_time - created_at).days

    if days_diff <= 0:
        return 1.0  # 新记忆无衰减

    # 指数衰减公式: decay_rate^(days / period)
    periods_passed = days_diff / decay_period_days
    decay_factor = decay_rate ** periods_passed

    return max(0.0, min(1.0, decay_factor))  # 限制在 [0, 1] 范围


async def retrieve_user_memories_old(user_id: int, query: str) -> str:
    """
    Retrieves relevant memories for the user based on the query.
    Implements memory decay: older facts are penalized in scoring.
    """
    try:
        graphiti = get_memory_graphiti_client()
        if not graphiti: return ""

        group_id = f"user_{user_id}"

        # Use advanced search to get scores and edge details
        # EDGE_HYBRID_SEARCH_RRF is fast and effective
        results = await graphiti.search_(
            query,
            group_ids=[group_id],
            config=EDGE_HYBRID_SEARCH_RRF
        )
        await graphiti.close()

        if not results.edges: return ""

        # Combine edges with their scores
        scored_edges = []
        now = datetime.now()

        # Ensure lists are aligned (they should be from SearchResults)
        count = min(len(results.edges), len(results.edge_reranker_scores))

        for i in range(count):
            edge = results.edges[i]
            score = results.edge_reranker_scores[i]

            # --- Memory Decay Logic ---
            # Penalize score based on age.
            # Assume score is roughly 0.0 to 1.0 (or normalized RRF score).
            # Decay: Reduced by 10% every 30 days approximately.
            if edge.created_at:
                # Ensure timezone naivety/awareness compatibility
                edge_created = edge.created_at.replace(tzinfo=None) if edge.created_at.tzinfo else edge.created_at
                current_time = now.replace(tzinfo=None)

                days_diff = (current_time - edge_created).days
                if days_diff > 0:
                    # Decay factor: (0.9)^(months_passed)
                    decay_factor = 0.9 ** (days_diff / 30.0)
                    score *= decay_factor

            scored_edges.append((edge, score))

        # Re-sort based on decayed score
        scored_edges.sort(key=lambda x: x[1], reverse=True)

        # Select top 5-10 facts (Search config default is 10)
        top_edges = scored_edges[:10]

        # Format results
        memory_text = "\n".join([f"- {edge.fact}" for edge, _ in top_edges])
        return memory_text

    except Exception as e:
        logger.error(f"Memory retrieval failed: {e}")
        return ""
