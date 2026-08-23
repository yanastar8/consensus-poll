# ConsensusPoll

ConsensusPoll is a reusable GenLayer Intelligent Contract for decentralized binary polls.

It combines deterministic on-chain vote counting with GenLayer consensus verification, allowing the final poll outcome to be checked and stored with consensus reasoning.

## Features

- Create binary YES/NO or A/B polls
- Set a voting deadline
- Vote for either option
- Change an existing vote
- Prevent voting after the deadline
- Close polls after the deadline
- Deterministically calculate the poll result
- Verify the deterministic result through GenLayer consensus
- Store the consensus outcome and reasoning on-chain
- Query poll state and results

## How It Works

1. A poll is created with a question, two options, and a voting duration.
2. Participants vote for option A or option B.
3. A participant can change their existing vote before the deadline.
4. After the deadline, the poll can be closed.
5. The contract deterministically calculates the result from the stored vote counts.
6. `resolve_poll` uses GenLayer's comparative consensus mechanism to verify the deterministic result.
7. The consensus outcome and reasoning are stored with the poll.

## Consensus Verification

The contract separates deterministic computation from consensus verification.

The deterministic result is calculated directly from the vote counts:

- Option A has more votes → `A`
- Option B has more votes → `B`
- Equal votes → `DRAW`

GenLayer validators independently evaluate the deterministic result and provide a consensus outcome and reasoning.

This creates a reusable pattern where a deterministic smart-contract result can be independently verified through GenLayer consensus.

## Contract Methods

### Write Methods

- `create_poll(question, option_a, option_b, duration_seconds)`
- `vote(poll_id, vote_for_a)`
- `close_poll(poll_id)`
- `resolve_poll(poll_id)`

### Read Methods

- `get_poll(poll_id)`
- `get_results(poll_id)`
- `get_consensus(poll_id)`
- `get_count()`

## Example

A poll can be created:

```text
Question:
Should Bitcoin be above $100000 on August 31 2026?

Option A:
YES

Option B:
NO

If the final vote counts are:

YES: 1
NO: 0

the deterministic result is:

A

The `resolve_poll` method can then use GenLayer consensus to verify that result and store the consensus reasoning.

## Use Cases

ConsensusPoll can be used as a reusable primitive for:

- Community governance polls
- Decentralized predictions
- Binary decision systems
- DAO voting primitives
- Event outcome verification
- On-chain applications requiring deterministic results with independent consensus verification

## Repository

Source code:

https://github.com/yanastar8/consensus-poll

## License

MIT
