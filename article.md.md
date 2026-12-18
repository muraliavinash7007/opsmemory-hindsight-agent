I Built a Sales Agent That Remembers Every Deal It Lost

The first time Ramesh called back, my agent had no idea who he was. The second time, it made the exact same mistake. That was the bug I couldn't stop thinking about.

I build sales tooling for a living, and most of the AI agents I see have the same flaw: they have perfect recall of the current conversation and total amnesia about everything before it. A rep can lose a deal on Tuesday because of pricing, win a different deal on Wednesday with a discount workaround, and on Thursday the agent will walk into a nearly identical pricing objection like it has never seen one before.

So I built opsmemory-hindsight-agent — a Deal Intelligence Agent that doesn't just answer questions, it remembers outcomes. Every deal, every objection, every follow-up, and whether it worked or not. And it gets better the more deals it sees.

What the System Does

At a high level, the system is a Flask web app with three layers:

A chat interface where a rep can ask for help in plain English: "Ramesh is calling again, what should I say?"A deal store that holds structured deal data: contact, company, stage, objection, last interaction, and outcome.A memory layer powered by Hindsight, which turns past experiences into retrievable memory.A rep doesn't query a database. They ask a question, and the agent answers with context: what happened last time, what was tried, what worked, and what to try next.

The core loop is simple:javascriptRep asks -> Agent recalls similar past deals -> Agent synthesizes a playbook -> Rep acts -> Outcome is written back as memoryThat last step is the whole point. Most agents stop at the answer. This one closes the loop.

How It Hangs Together

The repo is intentionally small. I didn't want a microservices maze for a problem that is fundamentally about state.javascriptapp.py              # Flask routes, chat logic, memory write-back

deals.json          # Structured deal store (source of truth for deals)

templates/index.html # Chat UIapp.py does three jobs:

It serves the chat UI.It handles the chat turn: take the user's message, search memory, generate a grounded response.It persists the outcome of the interaction back to Hindsight.deals.json is the structured layer. Hindsight is the experiential layer. You need both. The JSON tells you what the deal is. Hindsight tells you what we learned from deals like it.

When a rep types "Price is high," the agent doesn't just pull a generic objection-handling script. It pulls:

The specific deal history for that contactSimilar pricing objections from other dealsThe outcome of those past attempts — did the discount work? Did the ROI framing work? Did we lose?That outcome data is what turns a chatbot into a colleague.

The Core Technical Story: Memory Is Not Retrieval, It's Judgment

Early on, I made the classic mistake. I thought memory was just vector search. Store the transcript, embed it, retrieve the top-k similar chunks. Done.

It didn't work. The agent would retrieve a transcript where we lost a deal and present it as a recommendation, because it looked semantically similar. It had no concept of "this worked" vs "this failed."

That is the difference between agent memory and a document store. Memory needs a valence: good outcome, bad outcome, and why.

I switched to using Hindsight for this exact reason. In the Hindsight docs, the core abstraction is not a document, it's an experience. You store what happened, what action was taken, and what the result was. Then when you query, you get back experiences, not just text.

The write path looks like this:python# After a rep logs an outcome, we write an experience

hindsight.write(

&#x20;   agent\_id="deal-agent",

&#x20;   content=f"Deal with {contact}: Objection was '{objection}'. "

&#x20;           f"We tried '{action}'. Outcome: {outcome}.",

&#x20;   metadata={

&#x20;       "contact": contact,

&#x20;       "objection\_type": objection\_type,

&#x20;       "outcome": outcome,  # won / lost / stalled

&#x20;       "deal\_value": deal\_value

&#x20;   }

)And the read path is where the judgment happens:python# When a rep asks for help, we recall similar experiences

memories = hindsight.recall(

&#x20;   agent\_id="deal-agent",

&#x20;   query=user\_message,

&#x20;   limit=5

)



\# We explicitly separate what worked from what didn't

wins = \[m for m in memories if m.metadata\["outcome"] == "won"]

losses = \[m for m in memories if m.metadata\["outcome"] == "lost"]The prompt to the model then becomes very different. It's not "here is some context." It's:

"Here are 2 times this approach won. Here are 3 times it lost. Don't repeat the losing pattern. Prefer the winning pattern, but adapt it to this deal's stage."That small change fixed the Ramesh problem.

A Concrete Example

Here's a real interaction pattern from the system:

Rep: Hi

Agent: Hi! Who are you following up with today?

Rep: Price is high

Agent: Got it. Are we talking about Ramesh? Last time, pricing was the blocker and we offered a 10% discount, but he went silent. Two other deals with the same objection closed when we reframed around ROI and offered a 3-month pilot instead of a discount. Do you want to try that play?

Rep: Ramesh is calling again, what should I say?

Agent: Don't lead with discount. Lead with: "Ramesh, last time cost was the concern. What if we start with a pilot for one team, so you see the return before committing?" He responded well to pilot language in his last call. If he pushes on price again, ask what budget he has approved, don't offer a number first.

Notice what the agent did. It didn't just remember Ramesh. It remembered what failed with Ramesh, what succeeded with similar deals, and it turned that into a concrete next line to say.

Without Hindsight, that second answer would have been: "Offer a discount." Which is exactly what lost the deal the first time.

Why This Architecture Scales

Three design decisions made this maintainable:

1\. Structured + Experiential Data, Not One or the Other

deals.json is great for "Show me all open deals over $10k in negotiation." Hindsight is great for "What have we learned about pricing objections in negotiation?" I stopped trying to make one system do both jobs.

2\. Write-Back on Every Turn

Most demos have a read-only agent. In production, an agent that doesn't learn is a liability. Every time a rep closes a loop — "We won," "We lost, he went with competitor X" — that gets written back. The memory gets more valuable over weeks, not less.

3\. Small, Explicit Metadata

I keep metadata tiny: contact, objection\_type, outcome, deal\_value. No 40-field schema. That makes recall fast and filtering trivial. If I need more detail, it's in the content string itself.

Lessons Learned

1\. Amnesia is the default failure mode for agents.

If your agent doesn't have a write-back loop, it will repeat mistakes forever. Building the recall is easy. Building the discipline to write outcomes back is the hard part.

2\. Outcome labels are more important than embeddings.

A perfect embedding of a failed play is still a failed play. I now treat outcome as a first-class filter, not a nice-to-have field.

3\. Reps don't want a summary, they want a line to say.

The most useful output of this system is not a dashboard. It's one sentence: "Say this next." If the agent can't produce that, the memory is not working.

4\. Start with one objection type and nail it.

I started with just "price is high." Once that loop worked — recall wins/losses, suggest a play, log outcome — adding "competitor," "no budget," "no decision maker" was trivial. If I had tried to build all of them at once, I would have built none of them well.

5\. Memory makes the agent feel like a teammate.

The moment the agent said "Last time we tried discount and it didn't work," reps started trusting it. Not because it was smarter, but because it remembered. That trust is the product.

What I Would Do Next

If I keep building this, the next step is automatic outcome detection. Right now, a rep has to tell the system "we won" or "we lost." I want the system to infer it from CRM updates and call transcripts, and write the experience without human input.

I also want to add time-decay. A win from 18 months ago should weigh less than a win from last week. Markets change. Memory should fade like human memory does, but never fully disappear.

The code is simple on purpose. The idea is not. Agents that remember what worked — and what didn't — will beat agents that just know more facts. I built this one to prove that to myself, and after watching it stop repeating the same pricing mistake with Ramesh, I'm convinced.

