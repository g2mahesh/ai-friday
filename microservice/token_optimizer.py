"""
Offline token estimator and prompt optimizer.
Uses ~4 chars/token heuristic (matches GPT tokenizer closely enough for budgeting).
No external downloads required.
"""

def count_tokens(text: str) -> int:
    """Estimate token count using the ~4 chars/token heuristic."""
    return max(1, len(text) // 4)


def build_optimized_prompt(
    user_query: str,
    context_chunks: list[str],
    system_prompt: str,
    max_total_tokens: int = 3000,
) -> tuple[list[dict], int]:
    """
    Builds a token-optimized messages list for the chat API.
    Fits as many context chunks as possible within the token budget.
    Returns (messages, estimated_token_count).
    """
    system_tokens = count_tokens(system_prompt)
    query_tokens = count_tokens(user_query)
    budget = max_total_tokens - system_tokens - query_tokens - 50  # 50 token buffer

    selected_context = []
    for chunk in context_chunks:
        chunk_tokens = count_tokens(chunk)
        if budget - chunk_tokens >= 0:
            selected_context.append(chunk)
            budget -= chunk_tokens
        else:
            break

    context_block = "\n\n".join(selected_context)
    if context_block:
        final_user_content = f"Relevant context:\n{context_block}\n\nQuestion: {user_query}"
    else:
        final_user_content = user_query

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": final_user_content},
    ]

    total = count_tokens(system_prompt) + count_tokens(final_user_content)
    return messages, total
