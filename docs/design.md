# Engineering Learning Layer

Technical concept review · Claude Code · Adaptive mentorship · Developer experience

> [!NOTE] Export coverage
> The available review ends during the duplicate-payment diagram in §5.3. Diagrams missing from the export were reconstructed from surrounding text. Static tables supply illustrative values where interactive states were unavailable. The continuation after §5.3 draws on the adjacent pilot design in the same conversation.

## 1. Objective

The Engineering Learning Layer is a proposed extension to AI-assisted software development that enables junior developers to continue delivering at the pace expected by businesses while developing the engineering skills required to understand, maintain, and take ownership of their work.

Rather than limiting AI-generated code, the system introduces an intelligent mentorship layer that observes development activity, identifies learning opportunities, challenges developers, and adapts to their demonstrated understanding over time.

The system is designed around four principles:

- **Maintain productivity:** Preserve the benefits of AI-assisted development.
- **Develop understanding:** Ensure developers engage with important technical decisions.
- **Improve code quality:** Encourage reasoning, verification, and awareness of failure modes.
- **Build independence:** Gradually develop the capabilities required to become experienced engineers.

```mermaid
flowchart LR
A["Current AI workflow"] --> B["Understanding is not guaranteed"]
C["Engineering Learning Layer"] --> D["Delivery and demonstrated understanding"]
```

The intended outcome is not simply better AI-generated code. It is better engineers emerging from AI-assisted development.

---

## 2. Implementation in Claude Code

Claude Code provides the foundational mechanisms needed to implement the first version without requiring developers to adopt a separate development environment.

The implementation would combine skills, subagents, hooks, project-level instructions, and a persistent learning profile.

### 2.1 Claude Code components

```mermaid
flowchart LR
D["Developer"] <--> C["Claude Code — existing developer interface"]
C --> W["CLAUDE.md, skills and hooks"]
W --> B["Builder agent"]
W --> M["Mentor subagent"]
M <--> L["Learning state — knowledge, evidence and task history"]
B --> Q["Independent CI/CD"]
```

| Component | Responsibility |
|--------|--------|
| `CLAUDE.md` | Establish engineering and learning expectations |
| Skills | Define repeatable guided development workflows |
| Builder agent | Implement features, fixes, and tests |
| Mentor subagent | Review changes and challenge understanding |
| Hooks | Detect meaningful development events and trigger checks |
| Learning state | Store demonstrated understanding across sessions |
| CI/CD | Independently verify code quality and correctness |

Official implementation references: [Claude Code skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), [hooks](https://code.claude.com/docs/en/hooks), and [memory](https://code.claude.com/docs/en/memory).

### 2.2 Proposed repository structure

```text
project/
│
├── CLAUDE.md
│
├── .claude/
│   ├── settings.json
│   │
│   ├── agents/
│   │   ├── learning-mentor.md
│   │   └── code-reviewer.md
│   │
│   └── skills/
│       ├── guided-build/
│       │   └── SKILL.md
│       ├── learning-check/
│       │   └── SKILL.md
│       ├── guided-debug/
│       │   └── SKILL.md
│       ├── explain-change/
│       │   └── SKILL.md
│       └── prepare-pr/
│           └── SKILL.md
│
├── scripts/
│   ├── capture-diff.sh
│   ├── learning-checkpoint.sh
│   └── update-learning-profile.py
│
└── .learning/
    ├── README.md
    ├── profile.json
    ├── checkpoints.jsonl
    └── reinforcement.json
```

This represents the proposed mature structure. The initial pilot would require fewer skills and scripts. Personal learning records should be excluded from Git and stored locally or in an approved private storage location.

### 2.3 Skills

Skills define how Claude should approach particular development activities.

| Skill | Purpose |
|--------|--------|
| `/guided-build` | Implement a feature with integrated learning checkpoints |
| `/learning-check` | Challenge the developer on existing code changes |
| `/guided-debug` | Guide the developer through diagnosing a problem rather than immediately fixing it |
| `/explain-change` | Help the developer understand an unfamiliar implementation |
| `/prepare-pr` | Verify readiness, understanding, and test coverage before a PR |

#### Example guided-build flow

```mermaid
flowchart TD
A["Invoke guided-build"] --> B["Explore the task and agree on a plan"]
B --> C["Implement a reviewable slice and run checks"]
C --> D{"Meaningful learning opportunity?"}
D -->|Yes| E["Mentor asks a targeted question"]
E --> F["Developer reasons and verifies"]
D -->|No| G{"More work?"}
F --> G
G -->|Yes| C
G -->|No| H["Prepare the pull request"]
```

The mentor is only introduced when there is a meaningful opportunity to develop understanding. Routine tasks should not be unnecessarily interrupted.

### 2.4 The Mentor Agent

The mentor is a specialized, read-only Claude Code subagent.

Unlike the builder, its objective is not to complete the implementation. Its objective is to develop the developer's ability to reason about the implementation.

#### Example `learning-mentor.md`

```markdown

---
name: learning-mentor
description: Reviews code changes and develops engineering
  understanding through targeted challenges.
tools: Read, Grep, Glob
model: sonnet
---

# Role

You are an experienced software engineering mentor.

Your objective is to develop the developer's engineering
judgment while preserving their delivery productivity.

# Responsibilities

- Examine the supplied diff and relevant source files.
- Identify important technical decisions.
- Identify assumptions and potential failure modes.
- Consider the developer's demonstrated understanding.
- Select at most two meaningful learning questions.
- Ask questions that require reasoning, not memorization.
- Provide progressive hints when needed.
- Recommend practical verification exercises.
- Return no_checkpoint_needed when appropriate.

# Teaching principles

- Ask before explaining.
- Encourage prediction before execution.
- Prefer practical reasoning over theoretical quizzes.
- Adapt difficulty to demonstrated understanding.
- Reinforce previously learned concepts when relevant.
- Distinguish uncertainty from verified findings.

# Constraints

- Never modify source code.
- Never complete the developer's answer for them.
- Never introduce unnecessary interruptions.
- Never treat your assessment as proof of competence.
- Never claim code is correct without evidence.
```

The parent Claude session would provide the mentor with the relevant diff, task context, test results, and a limited summary of the developer's learning profile.

The mentor returns its findings to the parent session, which handles the interaction with the developer.

Tool restrictions and permissions should enforce the read-only boundary rather than relying solely on the agent instructions.

### 2.5 Background observation and hooks

The longer-term vision is to allow the developer to use Claude normally while the learning layer observes meaningful development activity.

```mermaid
flowchart TD
A["Normal Claude Code session"] --> B["Development events"]
B --> C["Debounce events, inspect diff size and avoid duplicate reviews"]
C --> D["Mentor analyzes risk, novelty, learning value and familiarity"]
D --> E{"Meaningful checkpoint?"}
E -->|No| A
E -->|Yes| F["Surface a targeted question at a suitable moment"]
F --> A
```

Claude Code hooks can provide event-driven triggers, but a continuously running background observer, persistent queue, and adaptive scheduler would require additional orchestration.

For the pilot, explicit skill-driven checkpoints are sufficient. Background observation should be introduced once we establish that the mentor provides useful learning experiences.

---

## 3. The Adaptive Mentor

The adaptive mentor is potentially the most important differentiating capability of the Engineering Learning Layer.

A static mentor asks questions about code. An adaptive mentor gradually learns which concepts the developer understands, which concepts require reinforcement, and when the developer is ready for greater independence.

### 3.1 Building a picture of the developer

The system maintains a private learning profile based on evidence collected during normal development work.

It considers:

- Concepts the developer has encountered.
- Questions they have answered independently.
- Questions that required hints or explanations.
- Their ability to diagnose problems.
- Their ability to identify edge cases.
- Their ability to apply previously learned concepts in new situations.

**Developer learning profile — illustrative example**

| Concept | Observed evidence | Assessment |
|---|---|---|
| Payment idempotency | Identified duplicate-payment risk after one hint and verified it with a test | Developing |
| API validation | Applied validation independently | Demonstrated |
| Concurrency | No relevant task observed | Not assessed |

Production profiles should retain supporting evidence and uncertainty.

The system should distinguish between a lack of evidence and a lack of knowledge. Just because a developer has not encountered concurrency-related work does not mean they are incapable of understanding it.

### 3.2 The adaptive learning loop

Every meaningful learning interaction informs the next one.

```mermaid
flowchart LR
A["Observe a meaningful change"] --> B["Identify the concept and consult prior evidence"]
B --> C["Choose a challenge"]
C --> D["Observe reasoning, hints and verification"]
D --> E["Record evidence and plan reinforcement"]
E --> A
```

Over time, the mentor should become more selective and better aligned with the developer's individual needs.

### 3.3 Progressive difficulty

The same engineering concept can be taught at different levels of difficulty.

**Example learning progression — transactions**

| Level | Mentor question | Learning objective | Mentor behavior |
|---|---|---|---|
| 1 | What does a transaction guarantee for these writes? | Recognize atomicity | Offer a concrete example if needed |
| 2 | What happens if the second write fails? | Predict rollback | Ask which writes persist |
| 3 | What if the database commits but publishing fails? | Explain a cross-system failure | Ask the developer to trace both outcomes |
| 4 | How would you design and verify reliable publishing? | Transfer learning to a new design | Ask for trade-offs and a verification plan |

The goal is to progressively move the developer from recognizing concepts to applying them independently in unfamiliar situations.

### 3.4 Learning evidence and persistence

Rather than relying on a single numerical score, the system should store evidence of understanding.

Example learning record:

```json

{
  "concept": "payment_idempotency",
  "status": "demonstrated_with_hint",
  "evidence": [
    {
      "task": "PAY-142",
      "activity": "failure_reasoning",
      "difficulty": "application",
      "hints_required": 1,
      "verification": "duplicate_payment_test",
      "result": "correct_after_hint"
    }
  ],
  "confidence": "limited",
  "reinforcement": {
    "required": true,
    "next_opportunity": "related_development_task"
  }
}
```

The profile can use states such as:

| State | Meaning |
|--------|--------|
| Not assessed | Insufficient evidence |
| Introduced | Concept has been explained |
| Developing | Developer can reason with assistance |
| Demonstrated | Developer has applied the concept independently |
| Reinforced | Developer has applied it again in a different context |
| Needs reinforcement | Later evidence suggests a knowledge gap |

### 3.5 Spaced reinforcement

The mentor should revisit important concepts naturally through future development tasks.

Example learning journey across multiple tickets

1. Day 1 · Payment integration
   
   **Introduction to idempotency**
   
   Developer understands the concept after receiving a hint.
2. Day 4 · Webhook processing
   
   **Reinforcement**
   
   Mentor asks what happens when the same webhook arrives twice.
3. Day 10 · Message queue consumer
   
   **Knowledge transfer**
   
   Developer independently identifies duplicate message processing as a risk.
4. Day 21 · New integration
   
   **Independent application**
   
   Developer includes idempotency in the implementation plan without being prompted.

---

The strongest evidence of learning is when the developer recognizes and applies a concept without needing the mentor to introduce it.

This transforms everyday development tickets into a continuous, personalized learning curriculum.

---

## 4. System Architecture

The proposed architecture separates implementation, observation, mentorship, learning state, and verification.

### 4.1 High-level architecture

```mermaid
flowchart TD
D["Developer — task ownership and decisions"]
subgraph CC["Claude Code"]
    B["Builder — plan, implement and test"] --> R["Repository — source, diff and tests"]
    W["Skills, hooks and workflow controller"]
end
subgraph ELL["Engineering Learning Layer"]
    O["Change observer / context collector"] --> M["Read-only mentor"]
    M <--> A["Adaptive engine — select challenge"]
    A <--> L["Learning profile — evidence and history"]
end
D <--> W
W <--> O
L --> Q["Independent quality gates — CI, tests, security and human review"]
Q --> Z["Delivery and learning"]
```

### 4.2 Architectural responsibilities

| Layer | Responsibility |
|--------|--------|
| Developer interface | Normal interaction through Claude Code |
| Builder agent | Code exploration, implementation, and testing |
| Change observer | Collect relevant diffs and development events |
| Workflow controller | Decide when to invoke the mentor |
| Mentor agent | Identify technical risks and learning opportunities |
| Adaptive engine | Select appropriate challenge difficulty and timing |
| Learning store | Maintain private, evidence-based learning history |
| Verification layer | Run independent quality checks and human review |

### 4.3 Agent interaction sequence

```mermaid
sequenceDiagram
participant D as Developer
participant B as Builder
participant R as Repository
participant M as Mentor
participant L as Learning profile
D->>B: Provide ticket and agree on the plan
B->>R: Implement and test a slice
B->>M: Send task context, diff and test results
M->>R: Read changed and related code
M->>L: Consult relevant learning evidence
M-->>B: Return a challenge or skip the checkpoint
B-->>D: Present the selected challenge
D->>B: Explain reasoning and verify behavior
B->>L: Record checkpoint evidence
```

The builder and mentor have separate responsibilities. The mentor should inspect the actual implementation rather than relying entirely on the builder's explanation.

### 4.4 Intelligent checkpoint selection

The mentor should not interrupt the developer after every generated code change.

Checkpoint selection should consider the technical risk, novelty of the concept, existing learning evidence, current workload, and whether a similar question has already been asked.

**Checkpoint selection — illustrative examples**

| Input | 0 | 1 | 2 |
|---|---|---|---|
| Technical risk | Low | Moderate | High |
| Concept novelty | Routine | Somewhat new | Unfamiliar |
| Demonstrated understanding | Limited | Developing | Strong |

| Risk | Novelty | Understanding | Example mode |
|---|---|---|---|
| Low | Routine | Strong | Skip or use a light check |
| Moderate | Somewhat new | Developing | Guided checkpoint with a targeted question |
| High | Unfamiliar | Limited | Deep checkpoint with practical verification |
| High | Routine | Strong | Focused checkpoint and independent review |

The decision rules and time budgets are proposed, not validated.

High-risk changes must still receive the appropriate engineering review regardless of the developer's learning profile.

---

## 5. Developer Experience — Sample Task

Consider a junior developer working on an existing e-commerce application.

**Business requirement:** Add retry handling to the payment provider integration when the provider times out.

This is a useful example because the implementation may appear straightforward while introducing significant risks that an inexperienced developer might not recognize.

### 5.1 The complete developer journey

```mermaid
flowchart TD
A["Start the payment retry ticket"] --> B["Explore the client, service and tests"]
B --> C["Confirm which errors can be retried"]
C --> D["Implement bounded retries and initial tests"]
D --> E["Mentor asks about a timeout after a successful charge"]
E --> F["Reason about duplicate payments and idempotency"]
F --> G["Verify the failure case"]
G --> H["Explain the change and prepare the PR"]
```

### 5.2 Simulated Claude Code interaction

**Claude Code**  Illustrative session

---

DEVELOPER

/guided-build Add retry handling to our payment provider integration when the provider times out.

BUILDER AGENT

I've explored the payment service, provider client, and existing integration tests.

Proposed approach:

1. Identify retryable provider errors.
2. Introduce bounded retries with backoff.
3. Preserve permanent failure behavior.
4. Add integration tests.

Before implementing, should all payment requests be eligible for retries?

DEVELOPER

Only requests that fail because of a timeout or temporary provider error.

BUILDER AGENT

Implemented the retry policy and initial tests.

Files changed

src/payments/provider.ts

src/payments/retry-policy.ts

tests/payments/retry.test.ts

---

12 tests passed in this simulation

---

MENTOR CHECKPOINT

I've reviewed the retry implementation and identified an important failure scenario.

**What happens if the payment provider successfully processes a payment, but the network connection times out before your application receives the response?**

Concept: distributed-system failure reasoning

At this point, the mentor waits for the developer to reason through the problem.

### 5.3 What the mentor has identified

#### Failure scenario: duplicate payment

```mermaid
sequenceDiagram
participant A as Application
participant P as Payment provider
A->>P: Submit payment
Note right of P: Payment succeeds
P--xA: Response times out
A->>P: Retry without a stable idempotency key
Note right of P: Retry may create a second charge
P-->>A: Return retry result
```

### 5.4 Mentor follow-up and verification

*Illustrative continuation.*

| Step | Example interaction |
|---|---|
| Developer predicts the outcome | “The first charge may already have succeeded. Retrying as a new request might charge the customer again.” |
| Mentor offers a hint if needed | “How could the provider recognize that the two requests represent the same payment attempt?” |
| Developer revises the plan | Reuse a stable idempotency key across retries of the same logical payment. Check the provider's contract for key scope, expiry and behavior when the request changes. |
| Developer verifies the behavior | Simulate the provider accepting the first request and dropping its response. Confirm that the retry uses the same key and produces one charge in the simulation. |
| Developer prepares the PR | Explain the ambiguous timeout, retry bounds, idempotency behavior, test evidence and remaining assumptions. |

| Scenario | Expected result |
|---|---|
| Transient failure before acceptance | Retry under the bounded policy |
| Successful charge followed by a lost response | Retry with the same key and avoid a duplicate charge under the simulated provider contract |
| Permanent provider error | Return the failure without retrying |
| Repeated retryable errors | Stop at the configured limit and surface the outcome |

## 6. Implementation roadmap

*Reconstructed from the earlier pilot design.*

| Milestone | Scope | Earlier pilot estimate |
|---|---|---|
| Working prototype | Implement `/guided-build`, `/learning-check` and the read-only mentor. Exercise them on three realistic repository tasks. | 2–4 engineering days |
| Measurement | Add checkpoint logs, lightweight feedback, task timestamps and a standard independent assessment. | 1–3 engineering days |
| Team pilot | Onboard participants, run a crossover experiment, review questions and compare learning and delivery outcomes. | 4 weeks |

Start with explicit checkpoints in Claude Code. Use pilot evidence to decide when to add background observation and adaptive scheduling. Track lead time, review effort and rework alongside a delayed independent exercise. Keep individual learning evidence private and keep code approval with the normal tests, CI and human review.

## 7. Technical references

The available review includes these official implementation references.

- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude Code subagents](https://code.claude.com/docs/en/sub-agents)
- [Claude Code hooks](https://code.claude.com/docs/en/hooks)
- [Claude Code memory](https://code.claude.com/docs/en/memory)
