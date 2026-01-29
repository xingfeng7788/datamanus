import logging
import json
import asyncio
import traceback
from datetime import datetime, timezone
from typing import List, Dict, Any
from langchain_core.messages import HumanMessage

from src.database import SessionLocal
from src.models.user import User
from src.agents.llm import basic_llm
from src.utils.graphiti_utils import get_memory_graphiti_client
from src.utils.datetime_utils import get_cst_now
from libs.graphiti_core.nodes import EpisodeType
from libs.graphiti_core.search.search_config_recipes import (
    EDGE_HYBRID_SEARCH_RRF,
    COMBINED_HYBRID_SEARCH_RRF,
    NODE_HYBRID_SEARCH_RRF
)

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


async def _update_sql_profile(user_id: int, user_name: str, text_history: str) -> bool:
    """
    Generates profile from text and updates SQL database.

    Returns:
        bool: True if update succeeded, False otherwise
    """
    db = None
    try:
        # 1. Profile User
        logger.info(f"Generating profile for user {user_id}")
        profile = await _generate_user_profile(user_name, text_history)

        if not profile or (not profile.get("tags") and not profile.get("summary")):
            logger.warning(f"Empty profile generated for user {user_id}")
            return False

        # 2. Update SQL Database
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.error(f"User {user_id} not found in database")
                return False

            # Merge tags
            current_tags = user.tags if user.tags else []
            new_tags = profile.get("tags", [])
            if not isinstance(current_tags, list):
                current_tags = []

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
            logger.info(f"Updated user {user_id} profile: tags={len(merged_tags)}, "
                       f"summary_length={len(final_summary)} chars")
            return True

        except Exception as e:
            logger.error(f"Failed to update user DB for user {user_id}: {e}")
            if db:
                db.rollback()
            return False
        finally:
            if db:
                db.close()

    except Exception as e:
        logger.error(f"Profiling process failed for user {user_id}: {e}")
        return False


async def _ingest_graph_memory(user_id: int, user_name: str, text_history: str) -> bool:
    """
    Ingests chat history into Graphiti.

    Returns:
        bool: True if ingestion succeeded, False otherwise
    """
    graphiti = None
    try:
        graphiti = get_memory_graphiti_client()
        if not graphiti:
            logger.error(f"Failed to get Graphiti client for user {user_id}")
            return False

        group_id = f"user_{user_id}"
        now = datetime.now(timezone.utc)

        logger.info(f"Ingesting episode for user {user_id}, group_id: {group_id}, "
                   f"text_length: {len(text_history)} chars")

        # 添加episode到图数据库
        # 先尝试不更新社区（避免Pydantic验证错误）
        max_retries = 3
        backoff_factor = 2
        
        for attempt in range(max_retries + 1):
            try:
                episode_result = await graphiti.add_episode(
                    name=f"{user_name}'s conversation at {now.strftime('%Y-%m-%d %H:%M:%S')}",
                    episode_body=text_history,
                    source=EpisodeType.message,
                    source_description=f"Chat session with {user_name}",
                    group_id=group_id,
                    reference_time=now,
                    update_communities=False,  # 暂时禁用社区更新以避免Pydantic错误
                    custom_extraction_instructions=(
                        f"Extract facts about {user_name}'s preferences, interests, personal details "
                        "(name, job, location, hobbies), work context, technical skills, specific goals, "
                        "and instructions they gave. Focus on information about the user, not general knowledge. "
                        "Extract relationships between entities mentioned by the user."
                    )
                )

                logger.info(f"Successfully ingested episode for user {user_id}, "
                           f"episode_id: {episode_result.episode.uuid if episode_result and episode_result.episode else 'unknown'}, "
                           f"extracted {len(episode_result.nodes) if episode_result else 0} nodes, "
                           f"{len(episode_result.edges) if episode_result else 0} edges")
                break # Success

            except Exception as ingest_error:
                error_str = str(ingest_error).lower()
                # Check for fatal errors that shouldn't be retried
                if "insufficient_quota" in error_str:
                    logger.error(f"Quota exceeded for user {user_id}. Stopping ingestion. Details: {ingest_error}")
                    return False
                
                # Check for rate limits
                is_rate_limit = "rate limit" in error_str or "429" in error_str
                
                if is_rate_limit and attempt < max_retries:
                    wait_time = backoff_factor ** attempt * 2 # 2s, 4s, 8s...
                    logger.warning(f"Rate limit hit for user {user_id} (Attempt {attempt+1}/{max_retries}). Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                elif attempt == max_retries:
                    logger.error(f"Failed to ingest episode for user {user_id} after {max_retries} retries: {ingest_error}")
                    raise # Propagate to outer handler
                else:
                    # Non-rate-limit error, raise immediately
                    logger.error(f"Failed to ingest episode for user {user_id}: {ingest_error}")
                    raise

        # 验证写入：尝试立即搜索刚写入的内容
        try:
            test_results = await graphiti.search_(
                query=text_history[:100],  # 使用前100个字符作为测试查询
                group_ids=[group_id],
                config=EDGE_HYBRID_SEARCH_RRF
            )
            logger.info(f"Verification search returned {len(test_results.edges)} edges, "
                       f"{len(test_results.nodes)} nodes")
        except Exception as verify_error:
            logger.warning(f"Verification search failed (this is OK for new data): {verify_error}")

        return True

    except Exception as e:
        logger.error(f"Graphiti ingestion failed for user {user_id}: {e}")
        logger.error(traceback.format_exc())
        return False
    finally:
        if graphiti:
            try:
                await graphiti.close()
            except Exception as close_error:
                logger.warning(f"Error closing Graphiti client: {close_error}")


async def process_user_memory(
        user_id: int,
        user_name: str,
        chat_history: List[Dict[str, Any]],
        min_message_length: int = 10
) -> Dict[str, bool]:
    """
    Analyzes chat history to update user profile (summary, tags)
    and ingests the episode into the memory graph.
    Optimized to run tasks in parallel.

    Args:
        user_id: 用户ID
        user_name: 用户名
        chat_history: 聊天历史列表
        min_message_length: 最小消息长度，低于此长度的消息会被过滤

    Returns:
        Dict with success status: {"sql_profile": bool, "graph_memory": bool}
    """
    logger.info(f"Starting memory processing for user {user_id} ({user_name}), "
               f"chat_history length: {len(chat_history)} messages")

    # 1. Prepare full text for Profile analysis with better formatting
    full_text_history = ""
    message_count = 0

    for msg in chat_history:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")

        # 处理不同格式的content
        if isinstance(content, list):
            # Extract text parts from structured content
            text_parts = []
            for item in content:
                if isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
            content_str = " ".join(text_parts)
        elif isinstance(content, str):
            content_str = content
        else:
            logger.warning(f"Unexpected content type: {type(content)}, skipping")
            continue

        # 过滤太短的消息
        if len(content_str.strip()) < min_message_length:
            continue

        # 格式化消息
        full_text_history += f"{role.upper()}: {content_str.strip()}\n\n"
        message_count += 1

    if not full_text_history.strip():
        logger.warning(f"Empty chat history after processing for user {user_id}, skipping memory processing")
        return {"sql_profile": False, "graph_memory": False}

    logger.info(f"Processed {message_count} valid messages, total text length: {len(full_text_history)} chars")

    # 2. Run independent tasks in parallel with error handling
    results = await asyncio.gather(
        _update_sql_profile(user_id, user_name, full_text_history),
        _ingest_graph_memory(user_id, user_name, full_text_history),
        return_exceptions=True  # 不让一个任务的失败影响另一个
    )

    # 3. Check results
    sql_success = results[0] is not False and not isinstance(results[0], Exception)
    graph_success = results[1] is True

    if isinstance(results[0], Exception):
        logger.error(f"SQL profile update failed: {results[0]}")
    if isinstance(results[1], Exception):
        logger.error(f"Graph memory ingestion failed: {results[1]}")

    logger.info(f"Memory processing completed for user {user_id}: "
               f"SQL profile={'success' if sql_success else 'failed'}, "
               f"Graph memory={'success' if graph_success else 'failed'}")

    return {"sql_profile": sql_success, "graph_memory": graph_success}


async def retrieve_user_memories(
        user_id: int,
        query: str,
        max_results: int = 20,
        decay_rate: float = 0.95,
        decay_period_days: int = 30,
        enable_decay: bool = True,
        search_all_groups: bool = False
) -> str:
    """
    检索用户相关记忆,应用时间衰减算法。

    Args:
        user_id: 用户ID
        query: 查询字符串
        max_results: 返回的最大记忆数量 (默认20)
        decay_rate: 衰减率(每个周期保留的比例, 默认0.95更温和)
        decay_period_days: 衰减周期(天)
        enable_decay: 是否启用时间衰减 (默认True)
        search_all_groups: 是否搜索所有group_id (默认False)

    Returns:
        格式化的记忆文本
    """
    graphiti = None
    try:
        graphiti = get_memory_graphiti_client()
        if not graphiti:
            logger.warning(f"Graphiti client unavailable for user {user_id}")
            return ""

        group_id = f"user_{user_id}"
        group_ids = None if search_all_groups else [group_id]

        logger.info(f"Searching memories for user {user_id}, query: '{query}', group_ids: {group_ids}")

        # 策略1: 使用组合混合搜索 (edges + nodes + episodes)
        results = await graphiti.search_(
            query,
            group_ids=group_ids,
            config=COMBINED_HYBRID_SEARCH_RRF
        )

        logger.info(f"Search results - edges: {len(results.edges)}, nodes: {len(results.nodes)}, "
                   f"episodes: {len(results.episodes) if results.episodes else 0}")

        # 如果没有找到edges，尝试回退策略
        if not results.edges:
            logger.warning(f"No edges found with COMBINED search, trying EDGE_HYBRID_SEARCH_RRF")
            results = await graphiti.search_(
                query,
                group_ids=group_ids,
                config=EDGE_HYBRID_SEARCH_RRF
            )
            logger.info(f"Fallback search results - edges: {len(results.edges)}")

        # 如果还是没有结果，尝试搜索nodes
        if not results.edges and not results.nodes:
            logger.warning(f"No edges found, trying NODE_HYBRID_SEARCH_RRF")
            results = await graphiti.search_(
                query,
                group_ids=group_ids,
                config=NODE_HYBRID_SEARCH_RRF
            )
            logger.info(f"Node search results - nodes: {len(results.nodes)}")

        # 处理edges
        memory_items = []
        if results.edges:
            if enable_decay and results.edge_reranker_scores:
                # 应用记忆衰减并重排序
                scored_edges = _apply_memory_decay(
                    results.edges,
                    results.edge_reranker_scores,
                    decay_rate,
                    decay_period_days
                )
                logger.info(f"Applied decay to {len(scored_edges)} edges, "
                           f"top score: {scored_edges[0][1]:.4f} if scored_edges else 'N/A'")
            else:
                # 不使用衰减，直接使用原始分数
                scored_edges = list(zip(results.edges, results.edge_reranker_scores or [1.0] * len(results.edges)))
                scored_edges.sort(key=lambda x: x[1], reverse=True)

            # 选择 top N 记忆
            top_edges = scored_edges[:max_results]
            memory_items.extend([f"- {edge.fact}" for edge, score in top_edges])
            logger.info(f"Selected {len(top_edges)} top edges")

        # 处理nodes (如果edges不足)
        if len(memory_items) < max_results and results.nodes:
            remaining = max_results - len(memory_items)
            for node in results.nodes[:remaining]:
                if hasattr(node, 'summary') and node.summary:
                    memory_items.append(f"- {node.name}: {node.summary}")
                else:
                    memory_items.append(f"- {node.name}")
            logger.info(f"Added {min(remaining, len(results.nodes))} nodes to results")

        if not memory_items:
            logger.warning(f"No memories found for user {user_id}, query: '{query}'")
            return ""

        memory_text = "\n".join(memory_items)
        logger.info(f"Retrieved {len(memory_items)} total memories for user {user_id}")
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
