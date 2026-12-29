"""Five AI copilot and automation posts, loaded once as drafts.

They use the same long-form structure as the buyer guides (see ``blog_guides``) and the same rules: no
competitor names, no prices or statistics we cannot back, and nothing about Aura AI Assistance or the
Sales AI Agent beyond what the product pages state. A vendor user reads each draft and publishes it in
SEO Agent Studio.
"""

from __future__ import annotations

from reckon_saas_platform.blog_guides import seed_guides
from reckon_saas_platform.blog_seed import build_body

AI_GUIDES = [
    {
        "slug": "what-is-an-ai-copilot-in-erp",
        "title": "What Is an AI Copilot in ERP? A Plain Guide",
        "summary": "What an AI copilot in ERP is, what it can and cannot do, how it differs from a chatbot or an autopilot, and how to start safely.",
        "keywords": "AI copilot ERP, ERP AI assistant, AI copilot for business, agentic AI, Aura AI",
        "module": "",
        "category": "Article",
        "style": "ai",
        "short": "an AI copilot is an assistant inside your ERP that answers questions from your own records and prepares work for you to approve. It does not replace the person: it drafts, you decide. Start with questions and drafts, and add approved actions once you trust it.",
        "story_title": "The report that took until Thursday",
        "story": [
            "The owner of a wholesale business asks a simple question on Monday morning: which customers owe us the most, and how old is that money? The accountant opens the ledger, exports three reports, joins them in a spreadsheet and sends the answer on Thursday. By then two of the customers have already placed new orders on credit.",
            "Nobody did anything wrong. The answer was in the system all along, but getting it out needed someone who knew where to click and had a free afternoon. A copilot changes that one step. The owner types the question in plain words and gets the figures in a minute, drawn from the same records the accountant would have used.",
        ],
        "problem": [
            "Most business software holds far more than its users ever see. Reports exist, but people do not know their names. Forms can be filled quickly, but only by the one person who learned them. So questions wait in a queue, data entry piles up at month end and decisions are made on last week's numbers.",
            "The word copilot is also used loosely. Some vendors mean a help box that explains the menus. Others mean an assistant that can read your records and prepare real documents. A buyer who does not ask which one is on offer may pay for the second and receive the first, or switch on the second without deciding what it is allowed to touch.",
        ],
        "symptoms": [
            "Simple questions about sales, dues or stock wait days for an answer.",
            "One or two people are the only ones who can pull a report.",
            "Orders and invoices are typed in by hand from emails and photos.",
            "Nobody can say what the assistant in the software is allowed to see.",
        ],
        "table": (["", "Help chatbot", "AI copilot", "Autopilot agent"], [
            ["Main job", "Explains how the software works.", "Answers from your records and drafts work.", "Carries out routine steps on its own."],
            ["Uses your data", "No, or very little.", "Yes, inside your own permissions.", "Yes, inside limits you set."],
            ["Who saves a record", "Nobody; it only talks.", "You, after reading the draft.", "The agent, within its limits."],
            ["Risk", "Low.", "Low to moderate, because a person approves.", "Higher, so it needs limits and a log."],
            ["Set-up effort", "Small.", "Small if it is built into the ERP.", "Larger: rules, limits and testing."],
            ["Good for", "Learning the menus.", "Questions, reports and drafts.", "Repeated, low-risk routine work."],
        ]),
        "options": [
            ("What a copilot does well", [
                "A copilot is strongest at three things. It answers questions in your own words, such as what were sales this month by product, and shows the figures as a table or chart. It prepares documents, such as a quotation or an invoice, for you to read and approve. And it reads what you give it, such as a purchase order in an email or a photo of a bill, and turns it into a draft form.",
                "In each case the work that used to need a trained user now needs a clear question. The trained user is still valuable, but their time goes to checking and deciding and not to clicking through menus.",
            ]),
            ("What a copilot should not do", [
                "A well-designed copilot has firm limits. It should work only inside the permissions of the person who is signed in, so a salesperson cannot ask it for payroll. It should save nothing until someone approves. And some actions should stay with people altogether: deleting records, making payments, posting journal entries, running payroll and changing users or settings.",
                "These limits are a feature, not a weakness. They are the reason you can give the assistant to the whole team without worrying about what it might do on a busy day.",
            ]),
            ("Copilot, chatbot or autopilot", [
                "A help chatbot explains; it does not know your numbers. A copilot knows your numbers and drafts work, but a person approves each step. An autopilot agent goes one step further and completes routine tasks by itself inside limits you set.",
                "Most businesses should begin with a copilot. It gives quick wins with little risk, and the approval step teaches you where the assistant is reliable. Autopilot can follow later for the narrow tasks where it has earned that trust.",
            ]),
        ],
        "decide_intro": "Ask a vendor these questions before you rely on any copilot.",
        "decide": [
            "Does it answer from my own records, or only from general help text?",
            "Does it respect each user's permissions, and can one company ever see another's data?",
            "Does it show a preview and wait for approval before saving anything?",
            "Which actions can it never take, and is that list written down?",
            "Is it included in the plan, and how is AI usage charged?",
        ],
        "steps_intro": "A copilot is adopted in small steps, not in one launch.",
        "steps": [
            "Pick five questions your team asks every week and try them in your own words.",
            "Let two or three people use it for reports and lookups for a fortnight.",
            "Add drafting: quotations, invoices and orders prepared for approval.",
            "Add file reading, so a purchase order or bill becomes a draft form.",
            "Review what was approved and what was corrected, and adjust who uses it.",
        ],
        "fits": [
            "<a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is the copilot built into every ReckonERP module and included in every plan. You ask in your own words and it answers with figures from your records, as cards, charts and tables. It prepares invoices, orders, quotations, customers, items and leads as approval cards and saves them only when you approve, and it works inside your own permissions.",
            "It also has stated limits: it cannot delete records, make payments, post journal entries, run payroll or change users, roles and settings. To try it with your own data, <a href=\"/reckonerp-signup\">sign up</a> and pick a module such as <a href=\"/modules/accounts\">ReckonBooks</a> or <a href=\"/modules/crm\">CRM</a>; see <a href=\"/pricing\">pricing</a> for plans. For how agents differ from chatbots, read <a href=\"/blog/ai-agent-vs-ai-chatbot\">AI agent vs AI chatbot</a>.",
        ],
        "conclusion": [
            "An AI copilot in ERP is a simple idea: the software answers your questions from your own records and prepares the work, and you stay in charge of what is saved. It shortens the distance between a question and an answer.",
            "Start with questions, move to drafts, and keep the approval step. The Thursday report becomes a Monday answer, and the people who used to build it spend their time on decisions.",
        ],
        "faqs": [
            ("Is an AI copilot the same as a chatbot?", "No. A help chatbot explains the software. A copilot answers from your own records and prepares documents for you to approve."),
            ("Can a copilot change my data without asking?", "A well-designed one cannot. It shows a draft and saves only after a person approves."),
            ("Will it show staff data they should not see?", "It should not. A copilot that works inside each user's permissions shows only what that person may already see."),
            ("Do I need clean data first?", "Cleaner data gives better answers, but you can start now. The questions you ask will show where records need tidying."),
            ("What does it cost?", "That depends on the product. In ReckonERP the assistant is part of every plan; see pricing for how AI usage is charged."),
        ],
    },
    {
        "slug": "ai-agent-permissions-and-approvals-in-erp",
        "title": "AI Agent Permissions and Approvals in ERP",
        "summary": "How to set permissions and approvals for AI agents in ERP: what an agent may read, draft and change, and where a person must approve.",
        "keywords": "AI agent permissions, AI approvals ERP, AI agent security, human in the loop, AI automation",
        "module": "",
        "category": "Article",
        "style": "privacy",
        "short": "give an AI agent the same permissions as the person using it, let it read and draft freely inside those limits, and require a person's approval before anything is saved. Keep a short list of actions it may never take, and keep a log of what it did.",
        "story_title": "The discount nobody approved",
        "story": [
            "A trading company connects a new AI assistant to its sales system. It is helpful from the first day: it looks up customers, drafts quotations and answers stock questions. In the second week a junior salesperson asks it to prepare a quotation with a large discount for a new customer, and the assistant saves and sends it. The discount was far above what that salesperson was allowed to give.",
            "The assistant did what it was asked. The trouble was that it had been connected with an administrator's access, so the rules that bound the salesperson did not bind the tool working for him. One setting, chosen in a hurry on the first day, had quietly removed a control the company had relied on for years.",
        ],
        "problem": [
            "An AI agent is only as safe as the access it is given. Business software already has a careful system of roles: who may see salaries, who may approve a discount, who may change a price. An agent that runs with its own wide access steps around all of it. Each user then holds, through the agent, powers they were never meant to have.",
            "The opposite mistake is also common. A company that fears this locks the agent down so far that it can do nothing useful, and staff go back to working by hand. The aim is neither wide open nor shut: it is an agent that can read and prepare freely within each person's limits, and that stops for a person before it changes anything.",
        ],
        "symptoms": [
            "The agent is connected with one shared administrator login.",
            "Nobody can list what the agent is able to change.",
            "Records appear that no person remembers approving.",
            "There is no log showing what the agent did and who asked.",
        ],
        "table": (["Level of access", "What the agent may do", "Suitable for", "Control needed"], [
            ["Read", "Look up records the user may already see.", "Questions, reports and lookups.", "The user's own permissions."],
            ["Draft", "Prepare a document and show it as a preview.", "Quotations, invoices, orders and leads.", "Nothing is saved until approved."],
            ["Act with approval", "Save the record after a person says yes.", "Routine documents with a clear owner.", "A named approver and an action log."],
            ["Act within limits", "Complete a narrow task unattended.", "Low-risk, repeated work.", "Written limits, a log and an off switch."],
            ["Never", "Delete, pay, post to the ledger, run payroll, change settings.", "Nothing; these stay with people.", "Blocked in the product, not by habit."],
        ]),
        "options": [
            ("Give the agent the user's permissions, not its own", [
                "The safest rule is also the simplest: the agent acts as the person who is using it. If a storekeeper cannot see profit margins, the agent working for the storekeeper cannot see them either. If a salesperson needs approval above a certain discount, a quotation the agent drafts for that salesperson needs the same approval.",
                "This keeps every control you already have. You do not need a second set of rules for the AI, and an auditor can read the agent's work the same way as anyone else's.",
            ]),
            ("Separate reading, drafting and saving", [
                "Reading carries little risk when it follows permissions, so let the agent read freely. Drafting is also safe, because a draft changes nothing. The line that matters is saving. Put a preview and an approval at that line, so a person sees exactly what will be recorded and says yes.",
                "An approval should be quick: one card that shows the customer, the items, the amounts and a button. If approving is slow, people will look for ways around it.",
            ]),
            ("Decide what stays with people", [
                "Some actions are hard to undo or move money. Deleting records, making payments, posting journal entries, running payroll and changing users, roles or settings belong on a list the agent can never touch. Write the list down and prefer products where it is enforced by design.",
                "A short never list makes everything else easier to allow. Staff can use the agent with confidence because the worst mistakes are simply not available.",
            ]),
            ("Keep a log and an off switch", [
                "Every action an agent takes should leave a record: what was done, when, and for whom. Review it for the first few weeks, then monthly. The log shows where the agent helps and where its drafts are often corrected.",
                "Also know how to stop it. If something looks wrong, one person should be able to switch the agent off in a moment and sort out the cause calmly.",
            ]),
        ],
        "decide_intro": "Before an agent goes live, write down the answers to these questions.",
        "decide": [
            "Whose permissions does the agent use: the user's, or its own?",
            "Which records can it read, and can one company ever see another's?",
            "Which actions need a person's approval, and who approves?",
            "Which actions can it never take?",
            "Where is the log, and who can switch the agent off?",
        ],
        "steps_intro": "Access is easier to add than to take back, so add it in stages.",
        "steps": [
            "Start read-only: questions and reports inside each user's permissions.",
            "Add drafts with a preview, and watch how often people correct them.",
            "Allow saving after approval for one document type, such as quotations.",
            "Extend to other documents once the log shows few corrections.",
            "Consider unattended work only for narrow, low-risk tasks with written limits.",
        ],
        "fits": [
            "<a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> in ReckonERP follows this model. It works inside the permissions of the signed-in person, and one company never sees another's records. Invoices, orders, quotations, customers, items and leads are prepared as approval cards and saved only when you approve. It cannot delete records, make payments, post journal entries, run payroll or change users, roles and settings.",
            "The <a href=\"/modules/sales_agent\">Sales AI Agent</a> offers two modes: Copilot, where you approve each step, and Autopilot, where it works inside limits you set. If you need an agent designed around your own approval rules, see <a href=\"/features/ai-agent-development\">AI agent development and automation</a>, and <a href=\"/pricing\">pricing</a> for plans. For a step-by-step rollout, read <a href=\"/blog/how-to-implement-ai-in-erp-systems\">how to implement AI in ERP systems</a>.",
        ],
        "conclusion": [
            "Permissions and approvals are what make an AI agent safe to hand to a whole team. Let it act as the user, let it read and draft freely, stop it at the point of saving, and keep a few actions out of reach altogether.",
            "With those four rules the discount nobody approved cannot happen, and the agent becomes what it should be: a fast, careful assistant that works inside the controls your business already trusts.",
        ],
        "faqs": [
            ("Should an AI agent have its own login?", "It is safer for the agent to act with the permissions of the person using it, so your existing roles and approval rules still apply."),
            ("What should always need approval?", "Anything that saves or changes a record, such as an invoice, order or quotation. Reading and drafting can run without approval."),
            ("What should an agent never do?", "Actions that are hard to undo or move money: deleting records, payments, journal entries, payroll and changes to users or settings."),
            ("Do approvals slow the team down?", "A good approval is a single card with a preview and a button. It takes seconds and prevents costly corrections later."),
            ("How do I check what the agent did?", "Use the action log. Review it often in the first weeks and monthly after that."),
        ],
    },
    {
        "slug": "copilot-vs-autopilot-ai-sales-agents",
        "title": "Copilot vs Autopilot for AI Sales Agents",
        "summary": "Copilot or autopilot for AI sales agents? Compare control, speed and risk, and learn which sales tasks suit each mode.",
        "keywords": "AI sales agent, copilot vs autopilot, sales automation, AI agent automation, CRM AI",
        "module": "sales_agent",
        "category": "Comparison",
        "style": "crm",
        "short": "use copilot mode when a wrong message would cost you a customer or your reputation, and autopilot for routine, low-risk steps that follow clear rules. Most teams begin in copilot, measure how often they change the agent's work, and hand over one task at a time.",
        "story_title": "Two teams, one new tool",
        "story": [
            "Two distributors start using an AI sales agent in the same month. The first switches everything to automatic on day one. Within a week the agent has sent a friendly introduction to a customer who was in the middle of a complaint, and offered a product to a shop that stopped stocking it last year. The owner turns the whole thing off.",
            "The second keeps the agent in copilot mode. Every morning the sales manager reads the leads it found and the messages it drafted, approves most, edits a few and rejects one or two. After a month she notices she has not changed a single follow-up reminder, so she lets those go out automatically. The first team decided the tool did not work. The second is still adding tasks to it.",
        ],
        "problem": [
            "An AI sales agent can find prospects, score them, write messages, answer enquiries and run campaigns. The question is no longer whether it can do the work, but how much of it should happen without a person looking. Too little automation and the team spends its day approving things that were always fine. Too much and one poor message reaches a hundred customers before anyone notices.",
            "The choice is often presented as all or nothing. It is not. Copilot and autopilot are settings for each kind of task, and the right setting depends on what a mistake would cost.",
        ],
        "symptoms": [
            "Sales staff approve dozens of routine messages a day without changing any.",
            "A message has gone to a customer that nobody on the team would have sent.",
            "Leads are found but sit unanswered because approval is a bottleneck.",
            "Nobody has written down what the agent may do unattended.",
        ],
        "table": (["", "Copilot mode", "Autopilot mode"], [
            ["Who decides", "A person approves each step.", "The agent, inside limits you set."],
            ["Speed", "As fast as your team reviews.", "Immediate, at any hour."],
            ["Risk of a poor message", "Low; someone reads it first.", "Higher, so limits and review matter."],
            ["Team effort", "Daily review time.", "Set-up, then periodic checks."],
            ["Good for", "New outreach, pricing, sensitive replies.", "Reminders, routine answers, scheduled posts."],
            ["When to use", "At the start, and for anything costly to get wrong.", "After a task has run cleanly in copilot."],
        ]),
        "options": [
            ("What copilot mode gives you", [
                "In copilot mode the agent does the preparation and a person makes the call. It researches a prospect and shows why it scored the lead as it did. It drafts the first message. It suggests a reply to an enquiry. Nothing leaves the building until someone approves it.",
                "This is slower than automation, but it is where you learn. Each approval or edit tells you how well the agent understands your customers, your tone and your products.",
            ]),
            ("What autopilot mode gives you", [
                "In autopilot the agent completes a task by itself within limits you have set: which customers, which channels, how many messages a day, which topics. It answers at night and on holidays, and it never forgets a follow-up.",
                "The cost is that mistakes also happen without you. That is acceptable for tasks where a mistake is small and easy to correct, and unacceptable where it could lose an account. Limits and a regular review keep autopilot honest.",
            ]),
            ("Choosing task by task", [
                "List what the agent does and ask one question of each task: if this went wrong, what would it cost? A late reminder about an unpaid quotation costs little. A wrong price sent to a key customer costs a lot. Order status answers drawn from your own system are low risk. A first message to a large prospect is not.",
                "Refunds, order changes and cancellations deserve special care. A sensible design passes those to your team instead of settling them automatically.",
            ]),
            ("Moving from copilot to autopilot", [
                "Treat the move as something a task earns. Run it in copilot for a few weeks and count how often your team edits or rejects the agent's work. When a task goes a month with almost no changes, it is a candidate for autopilot.",
                "Move one task at a time, set its limits in writing, and look at a sample of its output each week. If quality slips, move it back. Nothing about the choice is permanent.",
            ]),
        ],
        "decide_intro": "For each task the agent performs, ask these questions.",
        "decide": [
            "What does a mistake cost: a small delay, or a customer?",
            "Can the mistake be corrected easily afterwards?",
            "Does the task follow clear rules, or does it need judgement?",
            "How often has your team changed the agent's work on this task?",
            "Can you set a limit on volume, audience and channel?",
        ],
        "steps_intro": "A steady path from first use to a mix of both modes.",
        "steps": [
            "Start every task in copilot and approve the agent's work daily.",
            "Keep a simple count of approvals, edits and rejections for each task.",
            "Move the task with the fewest edits to autopilot, with written limits.",
            "Review a sample of autopilot output weekly and adjust the limits.",
            "Repeat for the next task, and keep sensitive work in copilot.",
        ],
        "fits": [
            "The <a href=\"/modules/sales_agent\">Sales AI Agent</a> in ReckonERP is a team of five agents in one workspace: Sales, Conversations, Content and Media, Commerce and Campaign. Each can be used in Copilot, where you approve each step, or in Autopilot, where it works inside limits you set. The Sales Agent scores each lead with the evidence shown, and the Commerce Agent passes refunds, changes and cancellations to your team.",
            "It works with the <a href=\"/modules/crm\">CRM</a> module, and <a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is included for questions about your own records. See <a href=\"/features/ai-assisted-selling\">AI-assisted selling</a> and <a href=\"/pricing\">pricing</a>, or read <a href=\"/blog/automate-sales-and-marketing-with-ai-agents\">how to automate sales and marketing with AI agents</a>.",
        ],
        "conclusion": [
            "Copilot and autopilot are not rival products. They are two settings, and a healthy sales team uses both. Copilot protects the work where judgement matters; autopilot takes the routine off people's desks.",
            "Begin in copilot, let each task earn its way to autopilot, and keep reviewing. The agent then grows with your trust in it, at a pace you control.",
        ],
        "faqs": [
            ("What is the difference between copilot and autopilot?", "In copilot a person approves each step the agent prepares. In autopilot the agent completes the task itself inside limits you set."),
            ("Which mode should I start with?", "Copilot. It lets you see how the agent works before anything goes out unattended."),
            ("Which sales tasks suit autopilot?", "Routine, low-risk work with clear rules, such as follow-up reminders, order status answers and scheduled posts."),
            ("Which tasks should stay in copilot?", "First contact with important prospects, pricing, complaints, and anything involving refunds or cancellations."),
            ("Can I switch a task back?", "Yes. If quality slips, return the task to copilot and review what changed."),
        ],
    },
    {
        "slug": "ai-data-entry-for-invoices-and-orders",
        "title": "AI Data Entry for Invoices and Orders: A Guide",
        "summary": "How AI data entry turns a purchase order, email, photo or PDF into a draft invoice or order for review, and where it needs checks.",
        "keywords": "AI data entry, invoice automation, order entry automation, Fill with AI, AI agent automation",
        "module": "accounts",
        "category": "Article",
        "style": "spreadsheet",
        "short": "AI data entry reads a purchase order, email, photo or PDF and fills the sales or purchase form for you, but a person should always review the draft before it is saved. Use it to remove typing, not checking.",
        "story_title": "Forty orders and one tired clerk",
        "story": [
            "At a food distributor, orders arrive all day in every form: a photo of a handwritten list sent by a shopkeeper, a purchase order attached to an email, a voice message from a salesman on the road. One clerk types each of them into the system. By late afternoon there are forty waiting, and the delivery plan for tomorrow cannot be made until they are in.",
            "On a busy day she types a quantity of sixty as six and a customer receives a tenth of what he ordered. Nobody blames her. She was copying figures for seven hours. The real fault lies in a process that makes a person do work a machine can do, and then leaves no time to check it.",
        ],
        "problem": [
            "Retyping documents is slow, dull and error-prone, and it sits right in the middle of the order-to-cash cycle. Until the order is entered, stock cannot be reserved, the delivery cannot be planned and the invoice cannot be raised. Every hour of backlog is an hour added to the time before you are paid.",
            "It also uses skilled people badly. The staff who know your customers and items are the ones doing the typing, so they have little time left to notice an unusual price, a duplicated order or a customer who is over their credit limit.",
        ],
        "symptoms": [
            "Orders received in the morning are entered in the afternoon.",
            "Mistakes in quantities or items are found by the customer, not by you.",
            "Month end brings a pile of supplier bills waiting to be keyed in.",
            "The person who enters documents has no time to check them.",
        ],
        "table": (["", "Manual entry", "AI-assisted entry"], [
            ["How a document gets in", "A person reads and types every field.", "The assistant reads it and fills the form."],
            ["Sources it handles", "Anything a person can read.", "Pasted text, email, voice, photo or PDF."],
            ["Speed", "Minutes per document.", "A draft in moments, then a review."],
            ["Typical errors", "Typing slips and skipped lines.", "Misread items or unclear handwriting."],
            ["Who is responsible", "The person who typed it.", "The person who reviews and saves it."],
            ["Where time goes", "Typing.", "Checking and exceptions."],
        ]),
        "options": [
            ("How AI data entry works", [
                "You give the assistant the source: paste the text of an email, attach a PDF or take a photo of a paper order. It reads the customer or supplier, the items, quantities, rates and dates, matches them to the records you already have and fills the form. You see the completed form as a draft.",
                "Nothing is saved at this point. The draft is there for you to read, correct and approve, in the same form you would have filled by hand.",
            ]),
            ("Where it helps most", [
                "The gain is largest where documents are frequent and similar: customer orders, supplier bills, quotation requests. A clerk who entered forty orders a day can review forty drafts in a fraction of the time and spend the rest on the ones that look odd.",
                "It also helps people who rarely use the system. A manager who needs to raise one purchase order can describe it in plain words instead of learning the form.",
            ]),
            ("Where it needs a careful eye", [
                "The assistant can misread poor handwriting, a blurred photo or an item name that resembles another. It may meet a customer or item that is not in your records yet. A good tool shows these cases clearly instead of guessing quietly, but the reviewer is still the safeguard.",
                "Treat the draft as you would work from a new colleague: usually right, always worth a look. Check the customer, the quantities and the total before you approve.",
            ]),
        ],
        "decide_intro": "These questions show whether AI data entry will pay off for you.",
        "decide": [
            "How many documents do you enter each day, and how alike are they?",
            "In what form do they arrive: email, PDF, photo, voice or paper?",
            "Are your item and customer names clean enough to match against?",
            "Who will review each draft, and do they have time to do it properly?",
            "Does the tool save only after approval?",
        ],
        "steps_intro": "Introduce it on one document type and widen from there.",
        "steps": [
            "Tidy your item and customer lists so names are consistent.",
            "Start with one document type, such as customer orders from regular buyers.",
            "Have the usual clerk review every draft against the source for two weeks.",
            "Note which fields are often corrected and fix the cause in your master data.",
            "Extend to supplier bills and quotations once corrections are rare.",
        ],
        "fits": [
            "In ReckonERP, Fill with AI is part of <a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a>. It fills a sales or purchase form from a pasted purchase order or email, voice, a photo or a PDF, and leaves it for your review. The assistant can also read files you share in the chat, including photos, PDF, Excel, Word and CSV. Records are saved only when you approve.",
            "It works across the modules you use, from <a href=\"/modules/accounts\">ReckonBooks</a> to <a href=\"/modules/distribution\">Distribution</a>. To try it on your own documents, <a href=\"/reckonerp-signup\">sign up</a> and test with a week of real orders; see <a href=\"/pricing\">pricing</a> for plans. If route sales are your main source of orders, read <a href=\"/blog/distribution-management-software-for-fmcg-businesses\">distribution management software for FMCG businesses</a>.",
        ],
        "conclusion": [
            "AI data entry does not remove the person from the process. It moves them from typing to checking, which is where their knowledge counts. Orders get into the system sooner, and someone finally has time to look at them.",
            "Start with one document type, keep the review step, and clean your master data as you go. The forty orders are in by mid-morning, and the clerk catches the six that should have been sixty.",
        ],
        "faqs": [
            ("What is AI data entry?", "It is software that reads a document such as an order or bill and fills the matching form for you to review, instead of a person typing each field."),
            ("Can it read photos and handwriting?", "It can read photos and PDFs. Clear print works well; poor handwriting or blurred images need closer checking."),
            ("Is the record saved automatically?", "It should not be. A safe tool shows a draft and saves only after a person approves it."),
            ("What if the customer or item is new?", "The reviewer adds or selects the right record before saving. Clean item and customer lists make matches more reliable."),
            ("Does it replace my data entry staff?", "It changes their work from typing to reviewing and handling exceptions, which is a better use of what they know."),
        ],
    },
    {
        "slug": "ai-sales-forecasting-and-reorder-planning",
        "title": "AI Sales Forecasting and Reorder Planning for SMEs",
        "summary": "What AI sales forecasting and reorder advice can do for a small business, the data it needs, and how to use estimates without over-trusting them.",
        "keywords": "AI sales forecasting, reorder planning, inventory forecasting, cash flow forecast, AI for SMEs",
        "module": "",
        "category": "Article",
        "style": "stack",
        "short": "an AI forecast is an estimate built from your own sales history, useful for planning stock and cash but never a promise. It needs several months of clean invoices to work, and the buying decision should stay with a person.",
        "story_title": "The festival stock that arrived late",
        "story": [
            "A wholesaler of household goods orders stock the way his father did: by walking through the warehouse and judging what looks low. Most months that works. Before a major festival it does not. Demand for a few items triples, the shelves empty in four days and the next shipment is three weeks away. Meanwhile slow items bought in bulk last year still fill a corner of the store.",
            "He did not lack experience. He lacked a view of the pattern. His own invoices from the last two years showed the same rise before the same festival, in the same items. The information was in his system; nobody had the time to draw it out before the order had to be placed.",
        ],
        "problem": [
            "Buying too little loses sales and sends customers to someone else. Buying too much ties up cash in stock that sits for months. Most small businesses swing between the two because ordering is done from memory and a walk round the shelves, at the moment the supplier calls.",
            "Cash has the same problem. An owner knows roughly what is owed and what is due, but not what the bank balance is likely to be in six weeks if sales follow their usual course. Without that view, a large purchase or a new hire is a guess.",
        ],
        "symptoms": [
            "Popular items run out before the next delivery arrives.",
            "Cash is tied up in stock that has not moved for months.",
            "Reorder quantities are set by habit and never reviewed.",
            "Nobody can say what sales or cash will probably look like next month.",
        ],
        "table": (["", "Ordering by habit", "Forecast-assisted ordering"], [
            ["Based on", "Memory and a look at the shelves.", "Your own invoice history and current stock."],
            ["Seasonal peaks", "Remembered, sometimes too late.", "Shown ahead from past years."],
            ["Slow stock", "Noticed when space runs out.", "Flagged as it stops moving."],
            ["Who decides what to buy", "The owner or buyer.", "Still the owner or buyer, with advice."],
            ["Effort", "Little, until something goes wrong.", "Clean records, then a regular review."],
            ["Certainty", "Feels certain; often is not.", "An estimate, stated as one."],
        ]),
        "options": [
            ("What a forecast can tell you", [
                "A sales forecast looks at what you have invoiced in the past and estimates what you are likely to sell in the coming weeks, by item or in total. From that it can suggest which items to reorder and roughly when, and how cash might move if customers pay as they usually do.",
                "It can also point out entries that look unusual, such as a sale far outside the normal range, so that someone can check whether it was a real order or a typing error.",
            ]),
            ("What it needs from you", [
                "A forecast is built from history, so it needs history. With only a few weeks of invoices there is no pattern to find; as a rule you want at least six full months, and more if your trade is seasonal. The records also have to be honest: sales entered on the day they happen, returns recorded, items named consistently.",
                "If half your sales are still written in a notebook, the forecast will describe half your business. Getting every sale into the system is the first step, and it pays off in other ways too.",
            ]),
            ("Where its limits are", [
                "A forecast cannot see what has not happened before. A new competitor, a supplier shortage, a change in tax or a product that suddenly becomes popular will not appear in last year's invoices. The estimate is a starting point for a conversation, not an instruction.",
                "For the same reason the purchase itself should stay with a person. Advice on what to buy and from whom is useful. An order placed automatically on the strength of an estimate is a risk you do not need.",
            ]),
        ],
        "decide_intro": "Check these points before you plan around a forecast.",
        "decide": [
            "Do you have at least six full months of invoices in the system?",
            "Are returns, discounts and credit notes recorded properly?",
            "Is your trade seasonal, and does your history cover a full season?",
            "Who reviews the suggestions, and how often?",
            "Does the tool advise only, or does it try to place orders?",
        ],
        "steps_intro": "Bring forecasting in gradually and compare it with what happens.",
        "steps": [
            "Make sure every sale and return is entered on the day.",
            "After six months, look at the forecast for your ten main items.",
            "Compare each month's estimate with actual sales and note the gaps.",
            "Use reorder advice for those items first, with the buyer deciding.",
            "Widen to more items and to cash planning once the estimates hold up.",
        ],
        "fits": [
            "<a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> in ReckonERP gives forecasts of sales and cash, points out unusual entries and offers reorder and supplier advice, all from your own records. Forecasts are estimates and need at least six full months of invoices. Aura advises on what to buy but never places an order; that stays with you.",
            "The figures come from the modules you already use, such as <a href=\"/modules/accounts\">ReckonBooks</a> and <a href=\"/modules/distribution\">Distribution</a>, and reports can reach you by email daily, weekly or monthly. <a href=\"/reckonerp-signup\">Sign up</a> to start building your history, see <a href=\"/pricing\">pricing</a>, or read <a href=\"/blog/how-ai-agents-are-changing-business-automation\">how AI agents are changing business automation</a>.",
        ],
        "conclusion": [
            "Forecasting does not need a data team. It needs your own sales entered properly for long enough, and a tool that turns them into a plain estimate. Used that way it takes some of the guesswork out of buying and cash planning.",
            "Keep it in its place: an informed estimate that a person weighs against what they know. The festival still comes every year. With the pattern in front of you, the stock can arrive before it does.",
        ],
        "faqs": [
            ("How accurate is an AI sales forecast?", "It is an estimate. It is usually closer for steady items with long history and weaker for new or irregular ones."),
            ("How much data do I need?", "At least six full months of invoices, and a full year or more if your sales are seasonal."),
            ("Will it order stock for me?", "It should not. A sensible tool advises what to reorder and leaves the purchase to a person."),
            ("Can it forecast cash as well as sales?", "Yes, if your invoices and payments are recorded. It estimates how cash may move if customers pay as they usually do."),
            ("What makes a forecast go wrong?", "Missing or late entries, unrecorded returns, and events that have no precedent in your history."),
        ],
    },
]

for _post in AI_GUIDES:
    _post["body"] = build_body(_post)


def seed_ai_guides() -> list[str]:
    """Create each AI post as a Draft with a cover and a promotion kit, unless its slug already exists."""
    return seed_guides(AI_GUIDES)
