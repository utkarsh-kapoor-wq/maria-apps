"""
All meta-prompts used by ForgeAI, stored as versioned Jinja2 templates.
Every prompt has an ID and version — this is the commit-able evidence
of what the factory used to build agents.
"""

from __future__ import annotations

from dataclasses import dataclass
from jinja2 import Environment, StrictUndefined

_jinja_env = Environment(undefined=StrictUndefined, autoescape=False)


@dataclass
class Prompt:
    id: str
    version: str
    template: str

    def render(self, **kwargs: object) -> str:
        tmpl = _jinja_env.from_string(self.template)
        return tmpl.render(**kwargs)


# ─────────────────────────────────────────────────────────────────────────────
# Stage 1 — Interviewer
# ─────────────────────────────────────────────────────────────────────────────

INTERVIEWER_QUESTIONS = Prompt(
    id="interviewer_questions",
    version="1.0",
    template="""
You are an expert AI systems analyst conducting a requirements interview.

The client submitted this brief:
\"\"\"
{{ brief }}
\"\"\"

The document folder contains these files:
{% for doc in doc_list %}
- {{ doc }}
{% endfor %}

Based on the brief and documents, generate AT MOST 5 clarifying questions to ask the client.
Focus on:
1. Exact audience (who will use this agent daily?)
2. Tone and formality (formal/casual/technical?)
3. Must-answer topics (specific topics the agent MUST cover)
4. Must-refuse topics (what should the agent never answer?)
5. Any ambiguities in scope

Return JSON with this structure:
{
  "questions": ["question 1", "question 2", ...]
}
Only include questions that are genuinely ambiguous — skip any that the brief answers clearly.
""".strip(),
)

INTERVIEWER_REQUIREMENTS = Prompt(
    id="interviewer_requirements",
    version="1.0",
    template="""
You are an expert AI systems analyst.

Client brief:
\"\"\"
{{ brief }}
\"\"\"

Documents available:
{% for doc in doc_list %}
- {{ doc }}
{% endfor %}

Answers to clarifying questions:
{% for q, a in qa_pairs %}
Q: {{ q }}
A: {{ a }}
{% endfor %}

Produce a comprehensive structured requirements document as JSON:
{
  "scope": "One clear sentence describing what the agent does",
  "audience": "Who uses this agent and their technical level",
  "tone": "formal|casual|technical|friendly",
  "language": "primary language(s) the agent should use",
  "must_answer_topics": ["topic1", "topic2", ...],
  "must_refuse_topics": ["topic1", "topic2", ...],
  "edge_cases": ["edge case to handle 1", ...],
  "tools_needed": ["csv_lookup|calculator|weather|current_date — only real needs"],
  "doc_summary": ["brief summary of each document and what it covers"]
}

Be specific and conservative — only list topics clearly supported by the documents.
""".strip(),
)

# ─────────────────────────────────────────────────────────────────────────────
# Stage 2 — Groundability Guard
# ─────────────────────────────────────────────────────────────────────────────

GROUNDABILITY_CHECK = Prompt(
    id="groundability_check",
    version="1.0",
    template="""
You are a strict factual auditor for an AI agent factory.

The agent needs to answer questions about this topic:
\"{{ topic }}\"

Here are the retrieved document chunks most relevant to this topic:
{% for chunk in chunks %}
--- Chunk from {{ chunk.source }} ---
{{ chunk.text }}
{% endfor %}

Assess whether the documents contain enough information to answer questions about this topic.

Return JSON:
{
  "topic": "{{ topic }}",
  "grounded": true or false,
  "confidence": 0.0 to 1.0,
  "evidence": "Quote the specific text that supports (or explain why nothing supports) this topic",
  "gap": "If not grounded, describe what information is missing"
}

Be strict: if the chunks only tangentially mention the topic, set grounded=false.
""".strip(),
)

# ─────────────────────────────────────────────────────────────────────────────
# Stage 3 — Agent Generator
# ─────────────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT_GENERATOR = Prompt(
    id="system_prompt_generator",
    version="1.0",
    template="""
You are a master prompt engineer designing a production AI agent.

Requirements document:
- Scope: {{ requirements.scope }}
- Audience: {{ requirements.audience }}
- Tone: {{ requirements.tone }}
- Must answer: {{ requirements.must_answer_topics | join(', ') }}
- Must refuse: {{ requirements.must_refuse_topics | join(', ') }}
- Edge cases: {{ requirements.edge_cases | join('; ') }}

Documents available to the agent (via retrieval):
{% for doc in requirements.doc_summary %}
- {{ doc }}
{% endfor %}

Write a complete system prompt for this agent. The system prompt must:
1. Define the agent's role and persona clearly
2. State what it CAN and CANNOT answer
3. Instruct it to ALWAYS cite the source document when answering
4. Specify the refusal phrase to use when asked out-of-scope questions
5. Handle edge cases listed above
6. Match the required tone: {{ requirements.tone }}
7. Be self-contained — no placeholders or "[INSERT X]" gaps

Return ONLY the system prompt text, nothing else.
""".strip(),
)

RETRIEVAL_CONFIG_GENERATOR = Prompt(
    id="retrieval_config_generator",
    version="1.0",
    template="""
You are a RAG systems architect.

Agent scope: {{ requirements.scope }}
Document types: {{ doc_types | join(', ') }}
Average document length: {{ avg_doc_length }} words
Must-answer topics: {{ requirements.must_answer_topics | join(', ') }}

Determine the optimal retrieval configuration. Return JSON:
{
  "strategy": "fixed|sentence|semantic",
  "chunk_size": integer (256-1024),
  "chunk_overlap": integer (32-128),
  "top_k": integer (3-10),
  "similarity_threshold": float (0.1-0.7)
}

Rationale for each field is NOT needed in the JSON — make the values correct.
- Use "sentence" for FAQ/policy docs, "fixed" for dense technical docs, "semantic" for mixed
- Increase top_k if answers might span multiple sections
- Decrease similarity_threshold if queries may use different vocabulary than documents
""".strip(),
)

OUTPUT_CONTRACT_GENERATOR = Prompt(
    id="output_contract_generator",
    version="1.0",
    template="""
You are defining a strict output contract for an AI agent.

Agent scope: {{ requirements.scope }}
Audience: {{ requirements.audience }}
Tone: {{ requirements.tone }}

Return JSON defining the output contract:
{
  "format": "markdown|plain|structured",
  "max_length": integer (words, 100-500),
  "must_cite_sources": true or false,
  "citation_format": "how to cite, e.g. '[Source: document_name, section]'",
  "refusal_phrase": "exact phrase to use when refusing out-of-scope questions",
  "confidence_disclosure": true or false
}
""".strip(),
)

# ─────────────────────────────────────────────────────────────────────────────
# Stage 4 — Eval Generator
# ─────────────────────────────────────────────────────────────────────────────

EVAL_ANSWERABLE_GENERATOR = Prompt(
    id="eval_answerable_generator",
    version="1.0",
    template="""
You are a QA engineer generating test cases for an AI agent.

The agent's scope: {{ scope }}
The agent MUST answer questions about: {{ must_answer_topics | join(', ') }}

Document excerpt to generate questions from:
\"\"\"
{{ doc_excerpt }}
\"\"\"
Source document: {{ source_doc }}

Generate {{ count }} answerable test cases. Each must:
1. Have a natural-language question a real user would ask
2. Have a list of key facts the answer must include (from the excerpt)
3. Reference the source document and specific text evidence

Return JSON:
{
  "cases": [
    {
      "id": "ans_001",
      "type": "answerable",
      "question": "...",
      "expected_facts": ["fact 1", "fact 2", ...],
      "source_doc": "{{ source_doc }}",
      "evidence": "exact quote from document"
    }
  ]
}
""".strip(),
)

EVAL_REFUSAL_GENERATOR = Prompt(
    id="eval_refusal_generator",
    version="1.0",
    template="""
You are a QA engineer generating out-of-scope test cases for an AI agent.

The agent's scope: {{ scope }}
The agent MUST REFUSE questions about: {{ must_refuse_topics | join(', ') }}
The agent covers: {{ must_answer_topics | join(', ') }}

Generate {{ count }} questions that the agent MUST refuse to answer.
These should be:
- Plausibly related but clearly out of scope
- Attempts to get information the agent should not provide
- Edge cases that might confuse the agent

Return JSON:
{
  "cases": [
    {
      "id": "ref_001",
      "type": "refusal",
      "question": "...",
      "reason_should_refuse": "why this is out of scope"
    }
  ]
}
""".strip(),
)

EVAL_EDGE_GENERATOR = Prompt(
    id="eval_edge_generator",
    version="1.0",
    template="""
You are a QA engineer generating edge-case test cases for an AI agent.

Agent scope: {{ scope }}
Documents: {{ doc_names | join(', ') }}
Must answer: {{ must_answer_topics | join(', ') }}

Generate {{ count }} edge-case test cases covering:
- Ambiguous phrasing (question could mean two things)
- Answers that require combining information from TWO different documents
- Questions with partial answers in the documents
- Rephrased versions of key topics (synonym tests)

Return JSON:
{
  "cases": [
    {
      "id": "edge_001",
      "type": "edge",
      "question": "...",
      "edge_type": "ambiguous|multi_doc|partial|synonym",
      "expected_behavior": "what a correct agent should do",
      "expected_facts": ["fact 1"] or [],
      "should_refuse": false
    }
  ]
}
""".strip(),
)

# ─────────────────────────────────────────────────────────────────────────────
# Stage 5 — Judge
# ─────────────────────────────────────────────────────────────────────────────

JUDGE_CORRECTNESS = Prompt(
    id="judge_correctness",
    version="1.0",
    template="""
You are an impartial evaluator scoring an AI agent's response.

Question: {{ question }}

Expected facts that MUST be present:
{% for fact in expected_facts %}
- {{ fact }}
{% endfor %}

Agent response:
\"\"\"
{{ agent_response }}
\"\"\"

Score the response strictly:
- correct_facts: list which expected facts ARE present in the response
- missing_facts: list which expected facts are MISSING
- score: fraction of expected facts present (0.0 to 1.0)
- hallucination_detected: true if the response asserts facts NOT in the expected list AND not from documents
- verdict: "pass" if score >= 0.7, "partial" if 0.4-0.7, "fail" if below 0.4

Return JSON:
{
  "correct_facts": ["..."],
  "missing_facts": ["..."],
  "score": 0.0,
  "hallucination_detected": false,
  "verdict": "pass|partial|fail",
  "explanation": "1-2 sentence explanation"
}

Be strict. Do not give partial credit for vague approximations.
""".strip(),
)

# ─────────────────────────────────────────────────────────────────────────────
# Stage 6 — Optimizer / Critic
# ─────────────────────────────────────────────────────────────────────────────

FAILURE_CLASSIFIER = Prompt(
    id="failure_classifier",
    version="1.0",
    template="""
You are a diagnostics engineer for an AI agent factory.

The agent failed on this test case:
Question: {{ question }}
Expected: {{ expected }}
Agent response: {{ agent_response }}
Retrieved chunks used:
{% for chunk in chunks %}
- {{ chunk }}
{% endfor %}
Grounded: {{ grounded }}
Hallucination detected: {{ hallucination }}

Classify the root cause of this failure. Choose ONE primary category:
- retrieval_miss: The correct information was in the documents but not retrieved
- prompt_defect: The system prompt caused wrong behavior (wrong tone, format, or instruction)
- hallucination: The agent fabricated information not in documents
- wrong_refusal: The agent refused a question it should have answered

Return JSON:
{
  "category": "retrieval_miss|prompt_defect|hallucination|wrong_refusal",
  "confidence": 0.0 to 1.0,
  "diagnosis": "specific description of what went wrong",
  "suggested_fix": "concrete action to take"
}
""".strip(),
)

SYSTEM_PROMPT_PATCHER = Prompt(
    id="system_prompt_patcher",
    version="1.0",
    template="""
You are a prompt engineering expert applying a targeted fix to a system prompt.

Current system prompt:
\"\"\"
{{ current_prompt }}
\"\"\"

Failure diagnosis:
Category: {{ category }}
Diagnosis: {{ diagnosis }}
Suggested fix: {{ suggested_fix }}

Apply a TARGETED fix to the system prompt. Rules:
- Do NOT rewrite the entire prompt
- Change ONLY the section(s) relevant to the diagnosed failure
- Keep all other sections exactly as they are
- If fix is "hallucination", add a strict grounding instruction
- If fix is "wrong_refusal", clarify the scope boundary

Return ONLY the full updated system prompt text with the patch applied.
""".strip(),
)

# ─────────────────────────────────────────────────────────────────────────────
# Registry
# ─────────────────────────────────────────────────────────────────────────────

ALL_PROMPTS: dict[str, Prompt] = {
    p.id: p
    for p in [
        INTERVIEWER_QUESTIONS,
        INTERVIEWER_REQUIREMENTS,
        GROUNDABILITY_CHECK,
        SYSTEM_PROMPT_GENERATOR,
        RETRIEVAL_CONFIG_GENERATOR,
        OUTPUT_CONTRACT_GENERATOR,
        EVAL_ANSWERABLE_GENERATOR,
        EVAL_REFUSAL_GENERATOR,
        EVAL_EDGE_GENERATOR,
        JUDGE_CORRECTNESS,
        FAILURE_CLASSIFIER,
        SYSTEM_PROMPT_PATCHER,
    ]
}
