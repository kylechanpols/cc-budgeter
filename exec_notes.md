
# Round 1 - CC for scaffolding
- Asked CC to plan and execute the first feature's POC - a bank statement parser POC that parses all bank statements and generate a .csv output of all parsed transactions.

## Setup
- 1x Product Manager Subagent
- 1x Fullstack Engineer Subagent
- 1x Scrum Master Subagent

Prompt for the agent:
```
Assume you are a staff engineer and you are building a new personal finance app 'Budgeter'. The product vision and planned features can be found in the PRD in @prd.md . 

We are now working on a POC for the parser feature that accepts the user's financial statements in different folders in a local environment. Then parse the statements and provide a .csv that has all the transactions combined. For simplicity, consider using Python for now, and we can work on refactoring it in other tech stacks if needed.

Pretend you also work with 3 other teammates - there's a product manager subagent, a full-stack engineer subagent, and a scrummaster subagent. Collaborate with them to plan on how you might go about creating this POC, and execute the plan.
```

Quick scaffolding was OK. However, a couple of issues I've noticed:

1. CC did not ask which bank the user will be using. They just assumed the user uses Chase, BoA and AMEX. I have a Synchrony credit card which is the main producer of PDF-only statements. Will follow up with CC about reading Synchrony statements.

2. The dedup logic is very simple - it's simply a for loop to check for duplicates. There has to be a more optimal solution here - some ideas include canonization (e.g. SQL), or maybe using some sort of hashset to store the unique set of items. Will check with CC about this in the next iter.