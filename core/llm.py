# ─────────────────────────────────────────────
#  ATLAS — LLM Client (Groq)
#  Rate-limited chat completion wrapper.
# ─────────────────────────────────────────────

import time
from openai import OpenAI
from config import GROQ_API_KEY, GROQ_BASE_URL, LLM_MODEL

_client = None

_last_call_time = 0
_tokens_used_this_minute = 0
_minute_start_time = 0

TOKEN_LIMIT_PER_MIN   = 5000
ESTIMATED_OUTPUT_TOKENS = 700
MIN_CALL_SPACING       = 15


def get_client():
    global _client
    if _client is None:
        _client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)
    return _client


def _estimate_tokens(text):
    return len(text) // 4


def _wait_for_token_budget(estimated_total):
    global _tokens_used_this_minute, _minute_start_time

    now = time.time()

    if now - _minute_start_time >= 60:
        _tokens_used_this_minute = 0
        _minute_start_time = now

    if _tokens_used_this_minute + estimated_total > TOKEN_LIMIT_PER_MIN:
        wait = 60 - (now - _minute_start_time) + 5
        if wait > 0:
            print(f"  [LLM] Token budget near limit ({_tokens_used_this_minute} used) — waiting {wait:.0f}s")
            time.sleep(wait)
            _tokens_used_this_minute = 0
            _minute_start_time = time.time()

    _tokens_used_this_minute += estimated_total


def _wait_for_full_reset():
    global _tokens_used_this_minute, _minute_start_time

    now = time.time()
    elapsed = now - _minute_start_time
    wait = max(65 - elapsed, 35)
    print(f"  [LLM] Rate-limited — waiting {wait:.0f}s for full reset")
    time.sleep(wait)

    _tokens_used_this_minute = 0
    _minute_start_time = time.time()


def call_llm(system_prompt, user_content, temperature=0.3, max_retries=5, model=None):
    """
    Single LLM call to Groq. Accepts optional model override.
    """
    global _last_call_time
    client = get_client()

    use_model = model or LLM_MODEL

    input_text = system_prompt + user_content
    input_tokens = _estimate_tokens(input_text)
    estimated_total = input_tokens + ESTIMATED_OUTPUT_TOKENS

    for attempt in range(max_retries):
        try:
            elapsed = time.time() - _last_call_time
            if elapsed < MIN_CALL_SPACING:
                wait = MIN_CALL_SPACING - elapsed
                print(f"  [LLM] Spacing calls — waiting {wait:.0f}s")
                time.sleep(wait)

            _wait_for_token_budget(estimated_total)

            _last_call_time = time.time()
            print(f"  [LLM] Calling {use_model} (~{estimated_total} tokens)...")

            response = client.chat.completions.create(
                model=use_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_content},
                ],
                temperature=temperature,
            )
            return response.choices[0].message.content

        except Exception as e:
            err = str(e).lower()
            if "rate_limit" in err or "429" in err:
                if attempt < max_retries - 1:
                    _wait_for_full_reset()
                else:
                    raise
            else:
                raise

    raise RuntimeError(f"LLM call failed after {max_retries} retries")
