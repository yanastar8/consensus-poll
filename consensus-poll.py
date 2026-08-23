# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

"""
ConsensusPoll
-------------

A reusable GenLayer Intelligent Contract for decentralized binary polls.

Features:
- Create binary polls
- Vote for option A or B
- Change an existing vote
- Close polls after a deadline
- Deterministic vote counting
- GenLayer comparative consensus verification
- Stored consensus outcome and reasoning
"""

from genlayer import *
import json
from datetime import datetime, timezone


def _now() -> u256:
    return u256(int(datetime.now(timezone.utc).timestamp()))


class ConsensusPoll(gl.Contract):

    # ===============================================================
    # POLL STORAGE
    # ===============================================================

    questions: TreeMap[u256, str]
    option_a: TreeMap[u256, str]
    option_b: TreeMap[u256, str]

    votes_a: TreeMap[u256, u256]
    votes_b: TreeMap[u256, u256]

    created_at: TreeMap[u256, u256]
    deadline: TreeMap[u256, u256]
    closed_at: TreeMap[u256, u256]

    status: TreeMap[u256, str]

    # poll_id:address -> vote
    voter_choice: TreeMap[str, bool]

    # Consensus result
    consensus_outcome: TreeMap[u256, str]
    consensus_reasoning: TreeMap[u256, str]

    next_id: u256

    # ===============================================================
    # CONSTRUCTOR
    # ===============================================================

    def __init__(self):
        self.next_id = u256(0)

    # ===============================================================
    # CREATE POLL
    # ===============================================================

    @gl.public.write
    def create_poll(
        self,
        question: str,
        option_a_value: str,
        option_b_value: str,
        duration_seconds: u256,
    ) -> u256:

        if not question:
            raise Exception("question required")

        if not option_a_value:
            raise Exception("option A required")

        if not option_b_value:
            raise Exception("option B required")

        if option_a_value == option_b_value:
            raise Exception("options must be different")

        if duration_seconds <= u256(0):
            raise Exception("duration must be positive")

        poll_id = self.next_id
        now = _now()

        self.questions[poll_id] = question
        self.option_a[poll_id] = option_a_value
        self.option_b[poll_id] = option_b_value

        self.votes_a[poll_id] = u256(0)
        self.votes_b[poll_id] = u256(0)

        self.created_at[poll_id] = now
        self.deadline[poll_id] = now + duration_seconds
        self.closed_at[poll_id] = u256(0)

        self.status[poll_id] = "open"

        self.consensus_outcome[poll_id] = ""
        self.consensus_reasoning[poll_id] = ""

        self.next_id = poll_id + u256(1)

        return poll_id

    # ===============================================================
    # VOTE
    # ===============================================================

    @gl.public.write
    def vote(
        self,
        poll_id: u256,
        vote_for_a: bool,
    ) -> None:

        if self.status[poll_id] != "open":
            raise Exception("poll is not open")

        if _now() > self.deadline[poll_id]:
            raise Exception("voting deadline has passed")

        sender = gl.message.sender_address.as_hex
        voter_key = str(poll_id) + ":" + sender

        # If the voter already voted, remove the old vote.
        if voter_key in self.voter_choice:

            old_vote = self.voter_choice[voter_key]

            if old_vote:
                if self.votes_a[poll_id] > u256(0):
                    self.votes_a[poll_id] -= u256(1)
            else:
                if self.votes_b[poll_id] > u256(0):
                    self.votes_b[poll_id] -= u256(1)

        # Store the new vote.
        self.voter_choice[voter_key] = vote_for_a

        if vote_for_a:
            self.votes_a[poll_id] += u256(1)
        else:
            self.votes_b[poll_id] += u256(1)

    # ===============================================================
    # CLOSE POLL
    # ===============================================================

    @gl.public.write
    def close_poll(
        self,
        poll_id: u256,
    ) -> str:

        if self.status[poll_id] != "open":
            raise Exception("poll is not open")

        if _now() <= self.deadline[poll_id]:
            raise Exception("deadline has not been reached")

        self.status[poll_id] = "closed"
        self.closed_at[poll_id] = _now()

        return self._calculate_result(poll_id)

    # ===============================================================
    # DETERMINISTIC RESULT
    # ===============================================================

    def _calculate_result(
        self,
        poll_id: u256,
    ) -> str:

        a = self.votes_a[poll_id]
        b = self.votes_b[poll_id]

        if a > b:
            return "A"

        if b > a:
            return "B"

        return "DRAW"

    # ===============================================================
    # GENLAYER CONSENSUS
    # ===============================================================

    @gl.public.write
    def resolve_poll(
        self,
        poll_id: u256,
    ) -> str:

        if self.status[poll_id] != "closed":
            raise Exception("poll must be closed before resolution")

        question = self.questions[poll_id]
        option_a_value = self.option_a[poll_id]
        option_b_value = self.option_b[poll_id]

        votes_a_value = str(self.votes_a[poll_id])
        votes_b_value = str(self.votes_b[poll_id])

        deterministic_result = self._calculate_result(poll_id)

        def judge() -> str:

            prompt = f"""
You are verifying the result of a decentralized binary poll.

Question:
{question}

Option A:
{option_a_value}

Option B:
{option_b_value}

Votes for option A:
{votes_a_value}

Votes for option B:
{votes_b_value}

Deterministic result:
{deterministic_result}

Determine whether the deterministic result is correct.

Rules:

1. If votes for A are greater than votes for B, outcome must be A.
2. If votes for B are greater than votes for A, outcome must be B.
3. If votes for A equal votes for B, outcome must be DRAW.
4. Do not use outside information.
5. Do not invent votes.

Return JSON only:

{{
    "outcome": "A" | "B" | "DRAW",
    "reasoning": "maximum 2 sentences"
}}
"""

            result = gl.nondet.exec_prompt(
                prompt,
                response_format="json",
            )

            outcome = str(
                result.get("outcome", "DRAW")
            ).strip().upper()

            if outcome not in ("A", "B", "DRAW"):
                outcome = "DRAW"

            reasoning = str(
                result.get("reasoning", "")
            )[:500]

            return json.dumps(
                {
                    "outcome": outcome,
                    "reasoning": reasoning,
                }
            )

        verdict_raw = gl.eq_principle.prompt_comparative(
            judge,
            principle=(
                "The outcome must exactly match the supplied vote totals. "
                "A is correct only when votes_a > votes_b. "
                "B is correct only when votes_b > votes_a. "
                "DRAW is correct only when votes_a == votes_b. "
                "The reasoning must use only the supplied poll data."
            ),
        )

        verdict = json.loads(verdict_raw)

        outcome = str(
            verdict.get("outcome", "DRAW")
        ).strip().upper()

        if outcome not in ("A", "B", "DRAW"):
            outcome = "DRAW"

        reasoning = str(
            verdict.get("reasoning", "")
        )[:500]

        self.consensus_outcome[poll_id] = outcome
        self.consensus_reasoning[poll_id] = reasoning

        return outcome

    # ===============================================================
    # GET COUNT
    # ===============================================================

    @gl.public.view
    def get_count(self) -> u256:
        return self.next_id

    # ===============================================================
    # GET POLL
    # ===============================================================

    @gl.public.view
    def get_poll(
        self,
        poll_id: u256,
    ) -> dict:

        return {
            "question": self.questions[poll_id],
            "option_a": self.option_a[poll_id],
            "option_b": self.option_b[poll_id],
            "votes_a": str(self.votes_a[poll_id]),
            "votes_b": str(self.votes_b[poll_id]),
            "status": self.status[poll_id],
            "created_at": str(self.created_at[poll_id]),
            "deadline": str(self.deadline[poll_id]),
            "closed_at": str(self.closed_at[poll_id]),
            "deterministic_result": self._calculate_result(poll_id),
            "consensus_outcome": self.consensus_outcome[poll_id],
            "consensus_reasoning": self.consensus_reasoning[poll_id],
        }

    # ===============================================================
    # GET RESULTS
    # ===============================================================

    @gl.public.view
    def get_results(
        self,
        poll_id: u256,
    ) -> dict:

        return {
            "option_a": str(self.votes_a[poll_id]),
            "option_b": str(self.votes_b[poll_id]),
            "result": self._calculate_result(poll_id),
        }

    # ===============================================================
    # GET CONSENSUS
    # ===============================================================

    @gl.public.view
    def get_consensus(
        self,
        poll_id: u256,
    ) -> dict:

        return {
            "outcome": self.consensus_outcome[poll_id],
            "reasoning": self.consensus_reasoning[poll_id],
        }