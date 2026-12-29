"""Five posts on Aura AI Assistance module by module, loaded once as drafts.

ReckonBooks (accounts), HRMS, Distribution, CRM and self-service implementation. Same long-form structure and
rules as the buyer guides (see ``blog_guides``). What Aura AI does in each module follows ``aura_content`` and
its feature page: approval cards do not exist in HR, forecasts belong to the modules that keep books, and its
stated limits are repeated where a post leans on them. A vendor user reads each draft and publishes it in SEO
Agent Studio.
"""

from __future__ import annotations

from reckon_saas_platform.blog_guides import seed_guides
from reckon_saas_platform.blog_seed import build_body

AURA_MODULE_GUIDES = [
    {
        "slug": "ai-assistant-for-accounting-software",
        "title": "AI Assistant for Accounting: Aura AI in ReckonBooks",
        "summary": "How Aura AI works in ReckonBooks: ask for sales, dues and profit, prepare invoices for approval, read bills and see cash forecasts.",
        "keywords": "AI accounting assistant, AI accounting software Bangladesh, invoice automation, Aura AI, ReckonBooks",
        "module": "accounts",
        "category": "Feature Guide",
        "style": "spreadsheet",
        "short": "in accounting, an AI assistant is most useful for three jobs: answering questions about sales, dues and profit from your books, preparing invoices and bills for you to approve, and reading supplier bills so nobody retypes them. It should never post entries or make payments by itself.",
        "story_title": "Month end, again",
        "story": [
            "It is the third of the month at a hardware wholesaler. The accountant has forty supplier bills to enter, the owner wants to know who has owed money for more than sixty days, and a customer is on the phone asking for a statement. Each job means a different screen and a different report, and all three are urgent.",
            "She is good at her work. What slows her is not skill but the number of small steps between a question and its answer. Finding the right report, setting the dates, exporting, sorting. Typing a bill line by line from a photo on her phone. By the time the books are closed, the figures the owner asked for are a week old.",
        ],
        "problem": [
            "Accounting software holds the answers to most questions a business owner asks, but only for someone who knows the report names and filters. So the accountant becomes a help desk, and the owner waits. Data entry competes with analysis for the same few hours, and data entry wins because it cannot be put off.",
            "There is also a fear that keeps AI out of the accounts: that a tool with access to the books might change them. That fear is reasonable. The answer is not to avoid assistants but to choose one with firm limits on what it can touch.",
        ],
        "symptoms": [
            "The owner waits days for figures that are already in the books.",
            "Supplier bills pile up at month end waiting to be typed in.",
            "The same bill is sometimes entered twice.",
            "Nobody looks at cash for the coming weeks until it is short.",
        ],
        "table": (["Job", "Without an assistant", "With an AI assistant"], [
            ["Asking for figures", "Find the report, set filters, export.", "Ask in your own words; get a table or chart."],
            ["Raising an invoice", "Fill the form field by field.", "Say what you need; approve the prepared invoice."],
            ["Entering supplier bills", "Type each line from paper or a photo.", "The form is filled from the photo or PDF for review."],
            ["Spotting a duplicate bill", "Found later, if at all.", "A warning that the bill may already be entered."],
            ["Cash outlook", "A spreadsheet, when there is time.", "A forecast from your own invoices."],
            ["Regular reports", "Prepared by hand each week.", "Sent by email on a schedule."],
        ]),
        "options": [
            ("Questions answered from your books", [
                "The simplest use is also the most valued. Ask what did we sell this month by customer, or who has owed us money for more than sixty days, and the answer comes back as figures, a chart or a table drawn from your own records. Nobody has to remember which report holds it.",
                "A question you ask often can be saved and sent by email every day, week or month to you and your colleagues. The Monday dues list then arrives without anyone preparing it.",
            ]),
            ("Documents prepared, not posted", [
                "Say make a sales invoice for a named customer and the assistant fills in the values and shows you the result. Nothing is saved until you approve. The same goes for orders, quotations, customers and items.",
                "For supplier bills, attach a photo or PDF, or paste the text of an email. The form is filled for you to review, the totals are checked, and you are warned if the bill may already be in the system. The accountant's job becomes checking and approving.",
            ]),
            ("Forecasts, with their limits", [
                "With enough history, the assistant can estimate coming sales and cash, point out unusual entries and advise what to reorder. Each forecast shows how far off it was in past months, which is the honest way to present an estimate.",
                "Enough history means at least six full months of invoices. And advice is all it is: the assistant suggests what to buy but does not place the order.",
            ]),
        ],
        "decide_intro": "For an assistant that touches your accounts, insist on these.",
        "decide": [
            "Does it answer from my own records, inside my own permissions?",
            "Is anything it prepares saved only after I approve?",
            "Is it unable to post journal entries, make payments or delete records?",
            "Does it check totals and warn about possible duplicate bills?",
            "Does it say how reliable its forecasts have been?",
        ],
        "steps_intro": "Bring it into the accounts team one job at a time.",
        "steps": [
            "Start with questions: dues, sales and profit, asked in your own words.",
            "Save the questions you ask weekly as emailed reports.",
            "Use it to prepare sales invoices and approve each one.",
            "Move supplier bills to photo or PDF entry, with the accountant reviewing.",
            "After six months of invoices, begin reading the sales and cash forecasts.",
        ],
        "fits": [
            "<a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is built into <a href=\"/modules/accounts\">ReckonBooks</a> and included in every plan. Ask about sales, purchases, profit and loss, dues, cash flow or stock and it answers with figures from your records. It prepares invoices, orders, quotations, customers and items as approval cards and saves only when you approve. Fill with AI fills a sales or purchase form from a pasted order, voice, a photo or a PDF for your review.",
            "It reads files in the chat, checks their totals and warns you if a bill may already be entered. Forecasts of sales and cash, unusual entries and reorder advice need at least six full months of invoices. It cannot delete records, make payments, post journal entries or change users, roles and settings. <a href=\"/reckonerp-signup\">Sign up</a> to try it, see <a href=\"/pricing\">pricing</a>, or read <a href=\"/blog/ai-data-entry-for-invoices-and-orders\">AI data entry for invoices and orders</a>.",
        ],
        "conclusion": [
            "In accounts, the value of an AI assistant is time: less of it spent finding reports and typing bills, more spent checking and advising. The safety comes from limits, so that the books change only when a person says so.",
            "Begin with questions, add prepared documents, and treat forecasts as estimates. Month end still arrives on the third, but the bills are in and the owner already has his list.",
        ],
        "faqs": [
            ("What can an AI assistant do in accounting software?", "It can answer questions from your books, prepare invoices and bills for approval, read supplier bills from a photo or PDF and send regular reports."),
            ("Can it post journal entries or make payments?", "A safe one cannot. Aura AI cannot post journal entries, make payments or delete records."),
            ("Can it read a supplier bill from a photo?", "Yes. It fills the purchase form from the photo or PDF and leaves it for you to review and save."),
            ("How does it avoid duplicate bills?", "When it reads a bill it warns you if the same bill may already be entered."),
            ("Are the forecasts reliable?", "They are estimates. Each one shows how far off it was in past months, and they need at least six full months of invoices."),
        ],
    },
    {
        "slug": "ai-assistant-for-hr-and-payroll",
        "title": "AI Assistant for HR and Payroll: Aura AI in HRMS",
        "summary": "How Aura AI helps HR teams: ask about attendance, leave and staff in plain words, get reports by email, and what it will not do.",
        "keywords": "AI HR assistant, AI for HR and payroll, HRMS Bangladesh, attendance reports, Aura AI",
        "module": "hrms",
        "category": "Feature Guide",
        "style": "people",
        "short": "in HR, use an AI assistant to answer questions about attendance, leave and staff in plain words and to send regular reports, and keep payroll and approvals with people. A well-designed assistant shows each person only what their login may open.",
        "story_title": "Who was absent last week?",
        "story": [
            "The managing director of a garment accessories factory asks the HR officer a simple question on Sunday morning: how many people were absent last week, and in which sections? The officer opens the attendance register, filters by date, exports to a spreadsheet, counts by section and replies after lunch. On Monday the question comes again with different dates.",
            "The officer has two hundred employees to look after, leave requests to process and a payroll run due in four days. Answering the same kind of question by hand, week after week, is the part of the job that adds least and takes most.",
        ],
        "problem": [
            "HR records are detailed and sensitive. Attendance, leave balances, shifts and salaries all live in the system, but getting a summary out of them usually means building a report. Managers therefore ask HR, HR builds it by hand, and the answer arrives when the moment has passed.",
            "Because the data is sensitive, HR is also where a careless tool would do most harm. An assistant that showed one employee another's salary, or changed a record without approval, would lose the trust of the whole company in a day. Any AI used here has to be bound tightly by permissions.",
        ],
        "symptoms": [
            "Managers ask HR for the same attendance summaries every week.",
            "Leave balances are checked by messaging the HR officer.",
            "Reports for management are rebuilt by hand each month.",
            "There is worry about who could see salary data through a new tool.",
        ],
        "table": (["Job", "Without an assistant", "With an AI assistant"], [
            ["Attendance summary", "Filter, export and count by hand.", "Ask in plain words; get a table or chart."],
            ["Leave questions", "Message HR and wait.", "Ask and see what your login allows."],
            ["Regular reports", "Rebuilt every week or month.", "A saved question sent by email."],
            ["How to do a task", "Ask a colleague or search a manual.", "Step-by-step guidance in the chat."],
            ["Payroll", "Run by HR.", "Still run by HR; the assistant does not run payroll."],
            ["Privacy", "Controlled by roles.", "The same roles apply to the assistant."],
        ]),
        "options": [
            ("Questions about attendance, leave and staff", [
                "Ask how many people were absent last week by section, who is on leave, or which employees have used most of their annual leave. The assistant reads the attendance and leave you have already recorded and answers with figures, a chart or a table.",
                "You can ask by typing or by voice, in English or Bangla, which suits supervisors on the factory floor who are not at a desk. The officer who used to build these summaries can now check them and move on.",
            ]),
            ("Reports that arrive by themselves", [
                "A question asked every week should not need asking. Save it once and the answer goes by email to you and your colleagues every day, week or month. The managing director gets Sunday's absence summary without anyone preparing it.",
                "The assistant also explains how to do things in the software. A new HR assistant can ask how to set up a shift or record a leave type and be shown the steps, one at a time.",
            ]),
            ("What stays with people", [
                "HR is the area where an assistant should do least by itself. It does not run payroll, and it does not change users, roles or settings. In HR nothing is created from an approval card at all: the assistant reads and reports, and people make the entries.",
                "It also works inside each person's permissions. A supervisor who can see only their own section sees only that section's answers, and salary data stays with the roles that already hold it.",
            ]),
        ],
        "decide_intro": "Before you allow an assistant near HR data, confirm these.",
        "decide": [
            "Does it show each user only what their own login may open?",
            "Is it unable to run payroll or change roles and settings?",
            "Can managers ask in their own language, by voice if needed?",
            "Can regular reports be scheduled by email?",
            "Is one company's data never visible to another?",
        ],
        "steps_intro": "A cautious rollout suits HR.",
        "steps": [
            "Check that roles are set correctly, since the assistant follows them.",
            "Let the HR team use it first for attendance and leave questions.",
            "Save the weekly and monthly summaries as emailed reports.",
            "Open it to section managers for their own teams.",
            "Review the questions people ask, and tidy the records they expose.",
        ],
        "fits": [
            "<a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is included in every plan of <a href=\"/modules/hrms\">Reckon HRMS</a>, which keeps employees, attendance, shifts, leave and payroll in one private workspace per company. Ask about attendance, leave or staff and it answers with figures, charts and tables from your own records, in English or Bangla, by typing or by voice. Saved questions can be emailed daily, weekly or monthly.",
            "It shows only what your own login may open, and one company never sees another's records. It cannot run payroll, delete records or change users, roles and settings. For the wider picture, read <a href=\"/blog/hr-and-payroll-automation-in-bangladesh\">HR and payroll automation in Bangladesh</a> and <a href=\"/blog/ai-agent-permissions-and-approvals-in-erp\">AI agent permissions and approvals in ERP</a>, or see <a href=\"/pricing\">pricing</a>.",
        ],
        "conclusion": [
            "In HR an AI assistant earns its place by answering and reporting, not by acting. It takes the repeated summaries off the HR officer's desk and gives managers their numbers when they ask.",
            "Keep payroll and every change with people, let roles decide what each person sees, and schedule the reports you rebuild most often. The question about last week's absences is answered before the director finishes his tea.",
        ],
        "faqs": [
            ("How can AI help an HR team?", "It answers questions about attendance, leave and staff from your records, sends regular reports and explains how to do tasks in the software."),
            ("Can the AI assistant run payroll?", "No. Payroll stays with your HR team. Aura AI cannot run payroll."),
            ("Can employees see each other's data through it?", "No. It shows each person only what their own login may open."),
            ("Can I ask in Bangla?", "Yes. You can ask in English or Bangla, by typing or by voice."),
            ("Does it change HR records?", "No. In HR it reads and reports; people make the entries."),
        ],
    },
    {
        "slug": "ai-assistant-for-distribution-and-inventory",
        "title": "AI Assistant for Distribution and Inventory Teams",
        "summary": "How Aura AI helps distributors: stock and dues on request, orders filled from a photo or message, reorder advice and sales forecasts.",
        "keywords": "AI for distribution, AI inventory management, FMCG distribution software Bangladesh, reorder advice, Aura AI",
        "module": "distribution",
        "category": "Feature Guide",
        "style": "route",
        "short": "for a distributor, an AI assistant is most useful for answering stock and dues questions on the spot, turning orders from photos and messages into draft documents, and advising what to reorder. Buying decisions and deliveries stay with your team.",
        "story_title": "The van that left half empty",
        "story": [
            "A beverage distributor loads six vans every morning. On Tuesday the van for the northern route leaves without two fast-selling items, because nobody realised the warehouse had run down over the weekend. The salesman finds out at the third shop. By the tenth he has stopped apologising and started taking orders he cannot fill.",
            "Back at the office the owner asks how much the retailers on that route owe, since the salesman is there anyway. The answer needs the accountant, who is at the bank. So the van comes home with unfilled orders and without the collections it could have made.",
        ],
        "problem": [
            "Distribution runs on a few numbers that change every hour: what is in the warehouse, what is on each van, who owes what, and what must be ordered from the supplier. They are all in the system by evening. During the day, when decisions are made, they are in people's heads and on scraps of paper.",
            "Orders make it worse. They arrive from retailers as photos of handwritten lists, voice notes and messages, and someone has to type each one before stock can be reserved. The faster the business sells, the further the office falls behind the road.",
        ],
        "symptoms": [
            "Vans leave without items that sell every day.",
            "Nobody on the road knows what a retailer owes.",
            "Orders from photos and messages are typed in hours later.",
            "Reorders are placed when a shelf is already empty.",
        ],
        "table": (["Job", "Without an assistant", "With an AI assistant"], [
            ["Stock check", "Phone the warehouse.", "Ask and get current stock from your records."],
            ["Retailer dues", "Wait for the accountant.", "Ask who owes what, and for how long."],
            ["Order entry", "Type from photos and messages.", "The order form is filled for review."],
            ["Reordering", "When someone notices a gap.", "Advice on what to reorder, from your history."],
            ["Daily summary", "Compiled by hand in the evening.", "Sent by email on a schedule."],
            ["Buying", "Decided by the owner.", "Still decided by the owner."],
        ]),
        "options": [
            ("Stock and dues on request", [
                "Ask which items are running low, or what the retailers on a given route owe, and the answer comes from your own records as a table. Ask by voice from a phone and a supervisor in the warehouse or a manager on the road can use it without sitting at a desk.",
                "A question worth asking daily can be saved and emailed each morning, so the loading plan starts from the real stock position and the collection list is in the salesman's hand before he leaves.",
            ]),
            ("Orders from photos, voice and messages", [
                "When a retailer sends a photo of a handwritten list or a message with quantities, the assistant reads it, matches the items to your own item list and fills the sales order for someone to review. Nothing is saved until that person saves it.",
                "The clerk who typed orders all afternoon now checks them, which is quicker and catches more mistakes. Orders reach the warehouse sooner, so tomorrow's vans are loaded against what was actually sold.",
            ]),
            ("Reorder advice and forecasts", [
                "From your invoice history the assistant can estimate coming sales, point out unusual entries and advise what to reorder and from which supplier. Each forecast shows how far off it was in past months, so you can judge how much weight to give it.",
                "It needs at least six full months of invoices, and it stops at advice. The purchase order is yours to place, because you know about the promotion next month and the supplier who is always late.",
            ]),
        ],
        "decide_intro": "A distributor should ask these questions.",
        "decide": [
            "Can staff ask from a phone, by voice, in their own language?",
            "Does it read orders from photos and messages into a draft?",
            "Does it answer from live stock and dues in my own records?",
            "Is reorder advice based on my history, with its past accuracy shown?",
            "Does it leave purchasing and saving to a person?",
        ],
        "steps_intro": "Start where the daily pain is greatest.",
        "steps": [
            "Keep your item list clean so orders can be matched reliably.",
            "Use the assistant for stock and dues questions each morning.",
            "Email the low-stock list and the collection list to the team daily.",
            "Move order entry to photo and message reading, with a reviewer.",
            "After six months of invoices, use reorder advice for your main items.",
        ],
        "fits": [
            "<a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is included in every plan of the <a href=\"/modules/distribution\">Distribution</a> module, which covers routes, deliveries, collections and stock for FMCG distributors. Ask about sales, dues or stock and it answers from your own records. Fill with AI fills a sales or purchase form from a pasted order, voice, a photo or a PDF for you to review, and nothing is saved until you save it.",
            "Forecasts of sales and cash and reorder and supplier advice need at least six full months of invoices, and Aura advises but never places an order. It cannot delete records or make payments. See the <a href=\"/industries/fmcg-distribution\">FMCG distribution</a> page and <a href=\"/pricing\">pricing</a>, or read <a href=\"/blog/ai-sales-forecasting-and-reorder-planning\">AI sales forecasting and reorder planning</a> and <a href=\"/blog/distribution-management-software-for-fmcg-businesses\">distribution management software for FMCG businesses</a>.",
        ],
        "conclusion": [
            "Distribution is decided by a handful of fast-moving numbers. An AI assistant puts those numbers in front of the people who need them, when they need them, and takes the typing out of order entry.",
            "Start with stock and dues, add order reading, and bring in reorder advice once you have the history. The northern van leaves full, and the salesman knows what to collect at every stop.",
        ],
        "faqs": [
            ("How does AI help a distribution business?", "It answers stock and dues questions from your records, fills orders from photos and messages for review, and advises what to reorder."),
            ("Can it read a handwritten order?", "It can read a photo of one and fill the order form. Clear writing works well; unclear lists need a closer check."),
            ("Will it place purchase orders?", "No. It advises what to reorder and leaves the order to you."),
            ("Can field staff use it?", "Yes. Questions can be asked by voice from a phone, in English or Bangla."),
            ("How much history do forecasts need?", "At least six full months of invoices."),
        ],
    },
    {
        "slug": "ai-assistant-for-crm-and-sales-teams",
        "title": "AI Assistant for CRM: Aura AI for Sales Teams",
        "summary": "How Aura AI helps sales teams in the CRM: ask about leads in plain words, prepare new leads for approval, and get pipeline reports by email.",
        "keywords": "AI CRM assistant, AI for sales teams, CRM software Bangladesh, lead management AI, Aura AI",
        "module": "crm",
        "category": "Feature Guide",
        "style": "crm",
        "short": "in a CRM, an AI assistant helps most by answering pipeline questions in plain words, preparing new leads for you to approve, and sending the team a regular summary. It supports the salesperson's memory; it does not replace the follow-up call.",
        "story_title": "The lead in the chat thread",
        "story": [
            "A solar equipment company gets enquiries by phone, by email and through a contact form. The sales manager asks each Monday how many new leads came in and which deals are close to a decision. Each of her four salespeople answers from memory, and the totals never match the CRM, because half the leads were never entered. They live in chat threads and notebooks.",
            "One of those leads, a school that wanted panels for its roof, asked for a quotation in a message three weeks ago. The salesperson meant to enter it that evening. He remembers it when the school's bursar calls to say they have chosen another supplier.",
        ],
        "problem": [
            "A CRM is only as good as what is put into it, and entering leads is the task salespeople like least. Every minute spent filling a form is a minute not spent selling, so entries are late, partial or missing. Managers then distrust the pipeline report and go back to asking people directly.",
            "Getting information out is no easier. Finding which leads have had no contact for two weeks, or how this month compares with last, means building a filter or a report. Few salespeople bother, so follow-ups depend on memory, and memory fails on the busiest days.",
        ],
        "symptoms": [
            "Leads sit in chat threads and notebooks, not in the CRM.",
            "The pipeline report and the team's own count never agree.",
            "Follow-ups are forgotten when a salesperson is busy.",
            "Managers cannot see which leads have gone quiet.",
        ],
        "table": (["Job", "Without an assistant", "With an AI assistant"], [
            ["Adding a lead", "Open the form and fill each field.", "Describe it; approve the prepared lead."],
            ["Pipeline questions", "Build a filter or ask each person.", "Ask in plain words; get a table or chart."],
            ["Quiet leads", "Noticed too late.", "Ask which leads have had no recent contact."],
            ["Weekly summary", "Compiled from memory on Monday.", "Sent by email on a schedule."],
            ["Details from a file", "Retyped from a card or email.", "Ask about the photo, PDF or document."],
            ["The follow-up itself", "The salesperson's job.", "Still the salesperson's job."],
        ]),
        "options": [
            ("Getting leads into the CRM", [
                "The quickest way to improve a CRM is to make entry painless. Tell the assistant about a new enquiry in a sentence, such as add a lead for a school that wants rooftop panels, with the contact's name and number, and it prepares the lead and shows it to you. Approve, and it is saved.",
                "Because it takes seconds and can be done by voice from a phone, a salesperson can add the lead on the way out of the meeting and not that evening, which is the difference between a full pipeline and a notebook.",
            ]),
            ("Asking the pipeline a question", [
                "Ask how many leads came in this month and from where, or which leads have not been contacted for two weeks. The answer comes from your CRM records as figures, a chart or a table, and each person sees only what their own login may open.",
                "For a manager this replaces the Monday round of questions. For a salesperson it is a morning list of whom to call, built from the records and not from memory.",
            ]),
            ("Reports and the limits of help", [
                "Save the weekly pipeline question once and it arrives by email every Monday for the whole team. Everyone starts the meeting from the same figures.",
                "The assistant does not make the call, judge the customer's mood or decide a discount. Those remain the work of selling. If you want agents that find new leads and answer customer messages, that is a separate set of tools that works alongside the CRM.",
            ]),
        ],
        "decide_intro": "Check these before relying on an assistant in your CRM.",
        "decide": [
            "Can a lead be added in a sentence, and is it saved only when approved?",
            "Does each salesperson see only what their login allows?",
            "Can I ask about the pipeline without building a report?",
            "Can summaries be emailed to the team on a schedule?",
            "Can it be used by voice from a phone?",
        ],
        "steps_intro": "Fix entry first, then reporting.",
        "steps": [
            "Agree as a team that every enquiry goes into the CRM the same day.",
            "Have each salesperson add leads through the assistant for two weeks.",
            "Ask the quiet-leads question every morning and act on the list.",
            "Save the weekly pipeline summary as an emailed report.",
            "Compare the report with reality each month and close the gaps.",
        ],
        "fits": [
            "<a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is included in every plan of the <a href=\"/modules/crm\">CRM</a> module, which keeps leads, deals, organizations and contacts in a private workspace. Ask about your leads and it answers with figures, charts and tables from your records. It prepares a lead as an approval card and saves it only when you approve, and you can ask by typing or by voice, in English or Bangla.",
            "It shows only what your own login may open, and saved questions can be emailed daily, weekly or monthly. To find new customers and answer messages, the <a href=\"/modules/sales_agent\">Sales AI Agent</a> adds five agents that share the same CRM. See <a href=\"/pricing\">pricing</a>, or read <a href=\"/blog/standalone-crm-vs-erp-integrated-crm\">standalone CRM vs ERP-integrated CRM</a> and <a href=\"/blog/ai-lead-generation-and-lead-scoring-agent\">AI lead generation and lead scoring</a>.",
        ],
        "conclusion": [
            "A CRM fails quietly, through leads that were never entered and follow-ups that were never made. An AI assistant removes the two excuses: entry takes a sentence, and the list of whom to call is one question away.",
            "Make same-day entry the rule, ask about quiet leads each morning, and let the weekly summary arrive by itself. The school that wanted rooftop panels gets its quotation the same week.",
        ],
        "faqs": [
            ("What does an AI assistant do in a CRM?", "It answers questions about your leads from your records, prepares new leads for approval and sends regular pipeline summaries."),
            ("Can it add leads for me?", "It prepares the lead from what you tell it and saves it only when you approve."),
            ("Will salespeople see each other's leads?", "Only if their permissions allow it. The assistant shows each person what their own login may open."),
            ("Does it contact customers?", "No. The CRM assistant answers and prepares. Outreach and customer messages are handled by separate sales agents, with your approval."),
            ("Can I get a weekly pipeline report by email?", "Yes. Save the question once and it is sent daily, weekly or monthly."),
        ],
    },
    {
        "slug": "self-service-erp-implementation-with-ai",
        "title": "Self-Service ERP Implementation with an AI Assistant",
        "summary": "How an AI assistant guides you through ERP setup yourself: company, users, items and opening data, step by step, without waiting.",
        "keywords": "self-service ERP implementation, ERP setup guide, AI ERP implementation, cloud ERP Bangladesh, Aura AI",
        "module": "",
        "category": "Tutorial",
        "style": "stack",
        "short": "you can set up a cloud ERP yourself if the software guides you through it: company details first, then users and roles, then items and customers, then opening balances. An AI assistant that answers from the product's own guides shortens each step, and nothing changes until you approve it.",
        "story_title": "Waiting for the consultant",
        "story": [
            "The owner of a spare-parts shop subscribes to an ERP in January. The vendor's implementation consultant is booked until the middle of February. For six weeks the shop pays for software it does not use and carries on with its old notebooks. When the consultant arrives, he spends the first day asking questions the owner could have answered in an afternoon: the company's details, the staff who need logins, the list of items.",
            "Nothing about that first day needed an expert. It needed someone to say what to do next and to explain each screen. The shop lost six weeks to a queue.",
        ],
        "problem": [
            "Implementation is the part of ERP that buyers fear most, with reason. It has a reputation for taking months, costing more than the licence and depending on outside people whose time is scarce. For a small business the delay alone can undo the decision to buy.",
            "Yet most of a small company's setup is ordinary work: entering who you are, who works for you, what you sell, whom you sell to and what your balances were on the day you start. People get stuck not because the work is hard but because they do not know the order, the meaning of a field or what to do when an import fails.",
        ],
        "symptoms": [
            "The subscription has started but nobody is using the system.",
            "Setup waits on a consultant's calendar.",
            "Staff do not know which step comes first.",
            "An import fails and nobody knows why.",
        ],
        "table": (["", "Consultant-led setup", "Self-service setup with an AI assistant"], [
            ["When you can start", "When the consultant is free.", "The day you subscribe."],
            ["Who does the work", "The consultant, with your answers.", "You, guided one step at a time."],
            ["Help when stuck", "Email or the next visit.", "Ask in the chat at that moment."],
            ["Knowledge left behind", "Mostly with the consultant.", "With your own team."],
            ["Suits", "Complex processes and customisation.", "Standard setup for a small or growing business."],
            ["Cost", "Quoted separately.", "Part of using the product."],
        ]),
        "options": [
            ("The four stages of a small ERP setup", [
                "Nearly every small setup follows the same order. First the company: name, address, currency, financial year and tax details. Second the people: who needs a login and what each may see. Third the master data: items, customers and suppliers. Fourth the opening position: stock on hand, what customers owe you, what you owe and your bank and cash balances on the start date.",
                "Doing them in this order matters. Users cannot be given roles before the company exists, and opening balances cannot be entered against items and customers that are not there yet.",
            ]),
            ("How an AI assistant guides each step", [
                "At each stage you ask the assistant what to do, in your own words: how do I add my staff, how do I import my item list, how do I enter opening stock. It answers from the product's own guides and shows the steps one at a time, so the explanation matches the screens in front of you.",
                "Where it prepares a record for you, such as a customer or an item, you see it first and nothing is saved until you approve. You can ask by typing or by voice, and in your own language, which helps when the person doing the setup is not the most technical member of staff.",
            ]),
            ("When to bring in a person", [
                "Self-service suits a standard setup. Some situations still call for an experienced implementer: several branches with different rules, years of history to migrate, links to other systems, or processes that need customisation. There a consultant's judgement saves more than it costs.",
                "The two approaches combine well. Do the standard setup yourself, learn the system as you go, and call on help only for the parts that are truly particular to your business.",
            ]),
        ],
        "decide_intro": "Self-service is a good fit if you can say yes to most of these.",
        "decide": [
            "Is your business a single company with fairly standard buying and selling?",
            "Do you have your item, customer and supplier lists in a spreadsheet?",
            "Can one person give a few hours a day for the first week?",
            "Does the software guide setup step by step and answer questions in the chat?",
            "Is paid help available later if you need customisation?",
        ],
        "steps_intro": "A realistic first fortnight.",
        "steps": [
            "Day one: enter company details and ask the assistant what to set up next.",
            "Add the staff who need logins and give each the right role.",
            "Clean your item, customer and supplier lists and import them.",
            "Enter opening stock, dues and balances as of your start date.",
            "Run real sales and purchases for a week, asking the assistant whenever you are unsure.",
        ],
        "fits": [
            "<a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is the agentic support included in every plan of every ReckonERP module. Ask it how to set up your company, import your data, create an invoice or run a report, and it answers from the product's own guides and shows the steps, so you can go live without waiting for a person. It walks you through company, users, items and opening data, in your own language, by typing or by voice.",
            "It works inside your own permissions, and nothing changes in your records until you review and approve it. <a href=\"/reckonerp-signup\">Sign up</a>, pick a module and a plan, and start the same day; see <a href=\"/features/modular-erp\">modular ERP</a> and <a href=\"/pricing\">pricing</a>. Implementation help, training and customisation remain available and are quoted separately. For costs, read <a href=\"/blog/erp-implementation-cost-in-bangladesh\">ERP implementation cost in Bangladesh</a>, and for the copilot idea, <a href=\"/blog/what-is-an-ai-copilot-in-erp\">what an AI copilot in ERP is</a>.",
        ],
        "conclusion": [
            "Most of a small ERP setup is ordinary work done in a sensible order. What people lack is a guide at their elbow, and an AI assistant that knows the product can be that guide on the day you subscribe.",
            "Follow the four stages, ask as you go, and keep expert help for what is truly unusual. The spare-parts shop that waited six weeks could have been issuing invoices in its first.",
        ],
        "faqs": [
            ("Can I implement an ERP without a consultant?", "For a standard small-business setup, often yes, if the software guides you step by step. Complex or customised setups still benefit from an implementer."),
            ("What should I set up first?", "Company details, then users and roles, then items, customers and suppliers, then opening stock and balances."),
            ("How does an AI assistant help with setup?", "It answers how-to questions from the product's own guides and shows the steps one at a time."),
            ("How long does self-service setup take?", "It depends on how clean your lists are. Many small businesses can enter the basics within the first week or two."),
            ("What if I get stuck?", "Ask the assistant first. For customisation or complex migration, implementation help is available and quoted separately."),
        ],
    },
]

for _post in AURA_MODULE_GUIDES:
    _post["body"] = build_body(_post)


def seed_aura_module_guides() -> list[str]:
    """Create each Aura AI module post as a Draft with a cover and a promotion kit, unless its slug already exists."""
    return seed_guides(AURA_MODULE_GUIDES)
