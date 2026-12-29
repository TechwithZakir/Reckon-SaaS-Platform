"""Five posts on the Sales AI Agent module, one per agent, loaded once as drafts.

Sales, Conversations, Content and Media, Commerce and Campaign. Same long-form structure and rules as the
buyer guides (see ``blog_guides``). Every claim about an agent comes from ``module_content.MODULE_DETAILS``;
a vendor user reads each draft and publishes it in SEO Agent Studio.
"""

from __future__ import annotations

from reckon_saas_platform.blog_guides import seed_guides
from reckon_saas_platform.blog_seed import build_body

SALES_AGENT_GUIDES = [
    {
        "slug": "ai-lead-generation-and-lead-scoring-agent",
        "title": "AI Lead Generation and Lead Scoring: How It Works",
        "summary": "How an AI sales agent finds new customers, researches their websites and scores each lead with evidence, in Copilot or Autopilot.",
        "keywords": "AI lead generation, AI lead scoring, AI sales agent, B2B lead generation Bangladesh, sales automation",
        "module": "sales_agent",
        "category": "Article",
        "style": "crm",
        "short": "an AI lead generation agent searches for businesses that match what you sell, reads their websites, scores each one by rules you can read, and adds the good ones to your CRM. Keep it in Copilot until you trust the scores, then let Autopilot work to a weekly target.",
        "story_title": "Two hundred names and no time",
        "story": [
            "A packaging supplier buys a list of two hundred companies. The sales team starts calling from the top. By Friday they have reached forty, found that half of them never buy packaging at all, and lost a week. The other hundred and sixty names sit in a spreadsheet nobody opens again.",
            "The list was not the problem. Nobody had looked at each company before picking up the phone: what it makes, whether it ships goods, how large it seems. That research takes ten minutes a company, and a salesperson with targets does not have two hundred times ten minutes. It is exactly the kind of work an AI agent can do first.",
        ],
        "problem": [
            "Finding new customers has two slow parts. The first is discovery: working out which businesses could use what you sell. The second is qualification: deciding which of them deserve a call this week. Most teams do both by hand, or skip the second and call everyone.",
            "The result is wasted effort and tired salespeople. Good prospects are buried among poor ones, follow-up depends on memory, and nobody can explain why one lead was chased and another ignored. When a manager asks where the pipeline will come from next month, the honest answer is a shrug.",
        ],
        "symptoms": [
            "Salespeople spend more time looking for leads than talking to them.",
            "Lists are bought or collected and then left unused.",
            "Nobody can say why a lead was rated hot or cold.",
            "The same company is entered in the CRM twice by different people.",
        ],
        "table": (["", "Manual prospecting", "AI lead generation agent"], [
            ["Finding prospects", "Searches, directories and bought lists.", "Searches by what you sell and where, or imports your list."],
            ["Research", "Ten minutes a company, when there is time.", "Reads each website and notes what it finds."],
            ["Scoring", "Gut feeling, different for each person.", "Rules you can read, explain and adjust."],
            ["Evidence", "Rarely written down.", "Each finding links back to its source."],
            ["Into the CRM", "Typed by hand, with duplicates.", "Approved leads sync without duplicates."],
            ["Who decides", "The salesperson.", "You in Copilot; the agent within a target in Autopilot."],
        ]),
        "options": [
            ("How the agent finds and researches leads", [
                "You describe what you sell and where you sell it, or you import a list you already have. The agent searches for businesses that fit, opens their websites and reads what they do, what they offer and how to reach them. Each finding is kept with a link to where it came from.",
                "This is the ten minutes of homework a careful salesperson would do, repeated for every name without getting bored. It does not replace the conversation. It makes sure the conversation starts with the right company.",
            ]),
            ("Why evidence matters in a score", [
                "A score with no reason is hard to trust. If the agent says a lead is strong, your team should be able to see why: the company sells in your region, it lists products that need what you supply, it has a working contact. Scores that follow written rules can be checked and changed when your market changes.",
                "Evidence also protects you from confident mistakes. When a score looks wrong, you open the source, see what the agent read and correct the rule, not just the one lead.",
            ]),
            ("Copilot first, Autopilot to a target", [
                "In Copilot the agent proposes leads and a person approves the ones that should enter the CRM. That is the right way to start, because it shows you how well the scoring matches your own judgement.",
                "Once approvals become routine, Autopilot can find and approve strong leads by itself up to a weekly target you set. A coverage view of leads by city shows where you are well covered and where you have barely started.",
            ]),
        ],
        "decide_intro": "Ask these questions of any lead generation tool.",
        "decide": [
            "Can I see the evidence behind every score?",
            "Can I read and change the scoring rules myself?",
            "Does it avoid duplicates when leads reach the CRM?",
            "Can I limit how many leads it approves each week?",
            "Can I see which sources bring leads that turn into deals?",
        ],
        "steps_intro": "A sensible first month looks like this.",
        "steps": [
            "Write a plain description of your ideal customer: what they do, where, and how big.",
            "Run a first search in Copilot and review every lead with its evidence.",
            "Adjust the scoring rules where your judgement and the score disagree.",
            "Send approved leads to the CRM and have the team follow them up.",
            "Set a weekly Autopilot target once approvals need few changes, and review lead sources monthly.",
        ],
        "fits": [
            "The Sales Agent is one of five agents in the ReckonERP <a href=\"/modules/sales_agent\">Sales AI Agent</a> module. It searches for customers that fit what you sell, reads their websites, scores each lead with the evidence shown and adds the good ones to your CRM without duplicates. Scores follow rules you can read, explain and adjust, and a coverage map shows your leads city by city.",
            "Use it in Copilot to approve each lead, or let Autopilot find and approve strong leads up to your weekly target. Leads land in the <a href=\"/modules/crm\">CRM</a>, where <a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> answers questions about them. See <a href=\"/features/ai-assisted-selling\">AI-assisted selling</a> and <a href=\"/pricing\">pricing</a>, or read <a href=\"/blog/copilot-vs-autopilot-ai-sales-agents\">Copilot vs Autopilot for AI sales agents</a>.",
        ],
        "conclusion": [
            "Lead generation fails when research is skipped, and research is skipped because it is slow. An AI agent does the slow part for every name and shows its reasons, so your team spends its hours on conversations that have a chance.",
            "Start in Copilot, tune the rules until the scores match your judgement, then give Autopilot a modest weekly target. The two hundred names become twenty worth calling, with a note on each explaining why.",
        ],
        "faqs": [
            ("What is an AI lead generation agent?", "It is software that searches for businesses matching what you sell, researches them and proposes the good ones as leads for your team."),
            ("How does AI lead scoring work?", "Each lead is rated against rules, such as location and fit with your products. A good tool shows the evidence behind every score."),
            ("Will it add leads without asking me?", "In Copilot a person approves each lead. In Autopilot it approves strong leads itself, up to a weekly target you set."),
            ("Can I use my own list?", "Yes. You can import a list and have the agent research and score those companies."),
            ("Does it create duplicates in the CRM?", "A well-built agent checks before it syncs, so approved leads reach the CRM once."),
        ],
    },
    {
        "slug": "omnichannel-ai-inbox-for-customer-messages",
        "title": "Omnichannel AI Inbox: WhatsApp, Messenger and Email",
        "summary": "One shared inbox for website chat, WhatsApp, Messenger, Instagram, Telegram and email, with AI reply drafts and handover to a person.",
        "keywords": "omnichannel inbox, AI customer support, WhatsApp business inbox, AI chat agent, customer service automation",
        "module": "sales_agent",
        "category": "Article",
        "style": "people",
        "short": "put every customer channel into one shared inbox, let the AI draft replies from your own help articles, and keep a person ready to take over. Turn on automatic replies only for the questions it answers well.",
        "story_title": "The message nobody saw",
        "story": [
            "A furniture shop sells through its website, a Facebook page and WhatsApp. On a Thursday evening a customer asks on Messenger whether a dining table can be delivered by Saturday. The person who watches Messenger is on leave. The message is seen on Monday, by which time the customer has bought from another shop.",
            "The shop did not lack staff or goodwill. It had five places where a customer could write and no single place where the team could read. Each channel belonged to whoever happened to have the phone, and when that person was away the channel went quiet.",
        ],
        "problem": [
            "Customers write wherever is convenient for them: the chat box on your site, WhatsApp, Messenger, Instagram, Telegram or plain email. Each has its own app, its own login and its own notification sound. A small team cannot watch them all, so answers are late, some are missed and two people sometimes reply to the same customer with different information.",
            "Much of what arrives is also the same question asked again: opening hours, delivery areas, how to return an item. Staff type the same answers many times a day while the unusual questions, the ones that need a person, wait in the same queue.",
        ],
        "symptoms": [
            "Messages on one channel go unanswered when one person is away.",
            "Customers get different answers from different staff.",
            "The same common questions are typed out again and again.",
            "Nobody knows how long customers wait for a first reply.",
        ],
        "table": (["", "Separate apps", "One AI-assisted inbox"], [
            ["Where messages arrive", "A different app for each channel.", "One shared page for every channel."],
            ["Who can answer", "Whoever holds that phone or login.", "Any team member, with teams and labels."],
            ["Common questions", "Typed by hand each time.", "Drafted from your own help articles."],
            ["Out of hours", "Wait until morning.", "Automatic replies, if you switch them on."],
            ["Difficult cases", "Mixed in with everything else.", "Handed to a person when the agent is unsure."],
            ["Reporting", "None, or a guess.", "Reports across every channel."],
        ]),
        "options": [
            ("One inbox for every channel", [
                "The first gain has nothing to do with AI. When website chat, WhatsApp, Messenger, Instagram, Telegram and email arrive on one page, a message can no longer hide in an app nobody opened. The team sees one queue, assigns conversations, adds labels and keeps saved replies for common answers.",
                "Working hours and reports come with it. You can see how many conversations arrived, on which channel, and how long the first reply took, which is the number customers feel most.",
            ]),
            ("AI replies from your own knowledge", [
                "The agent answers from material you give it: your help articles, files and web pages. It does not make up a delivery policy; it reads yours. By default it writes a draft and a person sends it, which is a safe way to learn how good the drafts are.",
                "When a kind of question is answered well every time, you can switch on automatic replies for it. Customers then get an answer in seconds at any hour, in the same words your team would have used.",
            ]),
            ("Handing over to a person", [
                "No agent should bluff. When a question falls outside what it knows, or a customer is upset, the right move is to pass the chat to a person on your team with the conversation so far. The customer should not have to repeat themselves.",
                "This handover is what makes automatic replies safe to use. The agent takes the routine load, and people keep the conversations where judgement and tact matter.",
            ]),
        ],
        "decide_intro": "Check these points before you choose an inbox.",
        "decide": [
            "Does it bring in every channel your customers use?",
            "Does the AI answer from your own articles and files, not from general knowledge?",
            "Are replies drafts by default, with automatic replies as your choice?",
            "Does it hand over to a person when it is unsure?",
            "Can you see response times and volumes by channel?",
        ],
        "steps_intro": "Set it up in stages so quality stays high.",
        "steps": [
            "Connect your channels so every message arrives in one place.",
            "Write or import help articles for your ten most common questions.",
            "Run with reply drafts and have staff approve or edit each one.",
            "Switch on automatic replies for the questions that rarely need editing.",
            "Review reports weekly and add articles for questions the agent could not answer.",
        ],
        "fits": [
            "The Conversations Agent in the ReckonERP <a href=\"/modules/sales_agent\">Sales AI Agent</a> module brings website chat, WhatsApp, Messenger, Instagram, Telegram and email into one shared inbox, with teams, labels, saved replies, working hours and reports. It answers from your own help articles, files and web pages, and hands the chat to a person on your team when it is not sure.",
            "Replies are drafts by default and become automatic only when you switch that on. A Help Center lets you publish articles in English and Bangla for the agent to answer from. Channels are connected on one <a href=\"/integrations\">Integrations</a> page; see <a href=\"/features/ai-assisted-selling\">AI-assisted selling</a> and <a href=\"/pricing\">pricing</a>, or read <a href=\"/blog/ai-agent-vs-ai-chatbot\">AI agent vs AI chatbot</a>. <a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is included.",
        ],
        "conclusion": [
            "Customers do not care which app they used. They care that someone answered, quickly and correctly. One inbox makes sure every message is seen; AI drafts take the repetition out; a clear handover keeps people on the conversations that need them.",
            "Start with the inbox and drafts, and add automatic replies one question type at a time. The Thursday message about the dining table gets its answer on Thursday.",
        ],
        "faqs": [
            ("What is an omnichannel inbox?", "It is one shared page where messages from every channel, such as website chat, WhatsApp, Messenger and email, arrive together for your team."),
            ("Will the AI reply to customers by itself?", "Only if you allow it. Replies are drafts by default, and you can switch on automatic replies for the questions it handles well."),
            ("Where do the AI's answers come from?", "From your own help articles, files and web pages, so replies follow your policies."),
            ("What happens when it cannot answer?", "It hands the chat to a person on your team, with the conversation so far."),
            ("Can several staff share the inbox?", "Yes. Teams, labels and saved replies let several people work the same queue without overlap."),
        ],
    },
    {
        "slug": "ai-content-agent-for-social-media-marketing",
        "title": "AI Content Agent for Social Media Posts and Videos",
        "summary": "How an AI content agent plans a week of posts, makes pictures, carousels and short videos with your logo, and publishes when you allow it.",
        "keywords": "AI content agent, AI social media marketing, AI post generator, social media automation, content calendar",
        "module": "sales_agent",
        "category": "Article",
        "style": "globe",
        "short": "an AI content agent plans a week of posts, writes them and makes pictures, carousels and short videos with your logo. Approve the calendar yourself at first, and let Autopilot publish daily picture posts once the drafts match your brand.",
        "story_title": "The page that went quiet in March",
        "story": [
            "A clothing brand opens a Facebook page with energy. For six weeks there is a post every day. Then the season gets busy, the one person who made the posts is needed in the shop, and the page falls silent. When a customer checks it in March, the last post is from January, and she wonders whether the business is still open.",
            "The owner knows the page matters. What she lacks is two free hours a day to think of an idea, write it, find or make a picture, size it for each platform and remember to post it. Marketing was the first thing to stop because it was the only work with no customer standing in front of it.",
        ],
        "problem": [
            "Regular posting is simple to describe and hard to keep up. Each post needs an idea, words, a picture or video in the right shape, the brand's logo in the right place and someone to publish it at a sensible time. Multiply that by several channels and by every day of the year.",
            "Small businesses rarely have a designer and a writer on hand. So the work is done in bursts, quality varies from post to post, and the look of the brand changes with whoever made the picture. Customers notice gaps and inconsistency more than they notice any single good post.",
        ],
        "symptoms": [
            "Posts come in bursts and then stop for weeks.",
            "Pictures are different sizes and styles from one post to the next.",
            "The logo is missing or in a different corner each time.",
            "Nobody knows which posts brought enquiries.",
        ],
        "table": (["", "Posting by hand", "AI content agent"], [
            ["Planning", "Decided on the day, if at all.", "A week of drafts in one click."],
            ["Words", "Written when someone has time.", "Drafted for you to approve or edit."],
            ["Pictures and video", "Made one at a time, or skipped.", "Pictures, carousels and short videos in the right shape."],
            ["Branding", "Depends who made it.", "Your logo in the position you choose, every time."],
            ["Publishing", "Someone must remember.", "Scheduled, or daily on Autopilot when you allow it."],
            ["Learning", "Guesswork.", "A calendar that shows what worked."],
        ]),
        "options": [
            ("From an idea to a week of posts", [
                "The agent starts with a plan. Tell it what you sell and who buys it, and it proposes a week of posts: what each one says, what it shows and when it should go out. You see the whole week as a calendar, approve what you like, edit what you do not and delete the rest.",
                "Planning a week at a time changes the work from a daily chore to a short weekly review. Twenty minutes on a Sunday can settle what the page will say until the next one.",
            ]),
            ("Pictures, carousels and short videos", [
                "Words are half a post. The agent also creates the picture, a carousel of several pictures or a short video, sized for the channel it is going to. Your logo is placed where you chose on every one, and a video can carry background music if you want it.",
                "Consistency is the real benefit. When every picture follows the same placement and style, a customer scrolling past recognises you before reading a word.",
            ]),
            ("Copilot review and Autopilot posting", [
                "In Copilot nothing is posted until you approve it. That is where to begin, because your first weeks of edits teach you where the drafts fit your voice and where they need a firmer brief.",
                "When the drafts are right more often than not, Autopilot can make daily picture posts and, if you allow it, publish them to your Facebook Page or LinkedIn. Videos and posts for other networks are prepared for you to publish yourself.",
            ]),
        ],
        "decide_intro": "These questions separate a useful content tool from a toy.",
        "decide": [
            "Does it plan ahead, or only write one post at a time?",
            "Does it make pictures and videos in the right size for each channel?",
            "Is your logo applied to everything automatically?",
            "Can you approve before anything is posted?",
            "Can you see afterwards which posts performed well?",
        ],
        "steps_intro": "Give it a month to settle into your brand.",
        "steps": [
            "Describe your products, customers and tone in a few plain sentences.",
            "Upload your logo and choose where it should sit.",
            "Generate a week of drafts and review every one in Copilot.",
            "Approve and schedule the week, then note which posts got a response.",
            "Allow Autopilot for daily picture posts once your edits become rare.",
        ],
        "fits": [
            "The Content and Media Agent in the ReckonERP <a href=\"/modules/sales_agent\">Sales AI Agent</a> module plans your week, writes the posts and creates pictures, carousels and short videos with your logo, with optional background music. A content calendar gives you a week of drafts in one click, then lets you approve, schedule and see what worked.",
            "On Autopilot it makes daily picture posts and, when you allow it, publishes them to your Facebook Page or LinkedIn. Videos and posts for Instagram, TikTok, X and YouTube are prepared ready for you to publish. See <a href=\"/features/ai-assisted-selling\">AI-assisted selling</a> and <a href=\"/pricing\">pricing</a>, or read <a href=\"/blog/automate-sales-and-marketing-with-ai-agents\">how to automate sales and marketing with AI agents</a>. <a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is included.",
        ],
        "conclusion": [
            "A page stays alive through steady, recognisable posts, and steadiness is what small teams find hardest. An AI content agent turns daily effort into a weekly review and keeps the brand looking like itself.",
            "Start in Copilot, approve a week at a time, and hand daily picture posts to Autopilot when you are comfortable. The page that went quiet in March keeps talking through the busy season.",
        ],
        "faqs": [
            ("What does an AI content agent do?", "It plans posts, writes them and creates pictures, carousels and short videos, ready for you to approve and publish."),
            ("Will it post without my approval?", "Not in Copilot. On Autopilot it publishes daily picture posts only to the pages you have allowed."),
            ("Can it use my logo?", "Yes. Your logo is placed in the position you choose on every picture and video."),
            ("Which channels can it publish to?", "It can publish to your Facebook Page and LinkedIn when allowed, and prepares posts for other networks for you to publish."),
            ("How much time does it save?", "It replaces daily content work with a short weekly review, though the amount depends on how much you edit."),
        ],
    },
    {
        "slug": "ai-commerce-agent-for-online-store-support",
        "title": "AI Commerce Agent for Online Store Customer Support",
        "summary": "How an AI commerce agent answers price, stock and order questions from your online store and courier data, and hands refunds to your team.",
        "keywords": "AI commerce agent, ecommerce customer support AI, order tracking chatbot, online store automation Bangladesh",
        "module": "sales_agent",
        "category": "Article",
        "style": "route",
        "short": "connect your online store and courier accounts so the agent can answer price, stock and order questions from real data, and make sure refunds, changes and cancellations go to a person. Start with reply drafts, then allow automatic replies for order status.",
        "story_title": "Where is my parcel?",
        "story": [
            "An online shop selling phone accessories gets about sixty messages a day. Forty of them are the same three questions: is this in stock, how much is it, and where is my order. One employee spends her whole day opening the store's admin page, finding the order, opening the courier's site, copying the status and pasting it into a chat.",
            "While she does that, a customer who wants to buy twelve items for an office waits two hours for a reply and gives up. The shop is busy all day and still loses its largest order of the week, because the routine questions and the valuable one stood in the same queue.",
        ],
        "problem": [
            "Online stores answer a great many questions whose answers already exist in a system. The price is in the catalogue. The stock is in the store. The parcel's position is with the courier. A person acts as the link between those systems and the customer, looking things up and typing them out.",
            "That work grows with every sale. Hiring more people to copy and paste is expensive, and at night or on holidays nobody is there at all. Meanwhile the requests that do need a person, such as a refund or a changed address, are delayed by the flood of simple ones.",
        ],
        "symptoms": [
            "Staff spend most of the day answering where is my order.",
            "Customers wait hours for a price or stock answer that is already in the system.",
            "Nobody replies at night or on holidays.",
            "Refund and change requests get lost among routine questions.",
        ],
        "table": (["", "Manual store support", "AI commerce agent"], [
            ["Price and stock answers", "Looked up by hand.", "Read from your store's products and stock."],
            ["Order status", "Open the store, then the courier site.", "Answered with courier tracking."],
            ["Out of hours", "No reply.", "Automatic replies, if you switch them on."],
            ["Refunds and cancellations", "Mixed in with everything else.", "Passed to your team."],
            ["Staff time", "Mostly copying and pasting.", "Mostly exceptions and larger sales."],
            ["Accuracy", "Depends on the person and the hour.", "Depends on the data in your store."],
        ]),
        "options": [
            ("Connecting the store and the couriers", [
                "The agent is only as good as what it can read. Connect your store, whether it runs on WooCommerce, Shopify or BigCommerce, and it can see products, stock and orders. Connect your courier accounts and it can see where each parcel is.",
                "Set-up is mostly a matter of granting access once. After that the answers come from live data, so a price change in the store is a price change in the replies.",
            ]),
            ("What it answers by itself", [
                "Three kinds of question suit an agent well: what does this cost, do you have it, and where is my order. Each has one correct answer that sits in a system. The agent finds it and replies in a sentence, with the tracking status for a delivery.",
                "By default these replies are drafts for your staff to send. Once you have seen that they are right, order status and stock answers are good candidates for automatic replies.",
            ]),
            ("What it passes to your team", [
                "Some requests change money or goods: a refund, a different size, a new address, a cancellation. These should not be settled by software acting alone. A sound design recognises them and passes them to a person with the order details attached.",
                "That split is the point. The agent clears the routine questions quickly so that your team has time for the cases with real consequences, and for the customer who wants twelve items.",
            ]),
        ],
        "decide_intro": "Before you connect an agent to your store, check these points.",
        "decide": [
            "Does it support the platform your store runs on?",
            "Does it connect to the couriers you use?",
            "Are replies drafts by default?",
            "Does it pass refunds, changes and cancellations to a person?",
            "Can you see what it answered and how often it handed over?",
        ],
        "steps_intro": "Roll it out on the simplest questions first.",
        "steps": [
            "Connect your store and check that products, stock and orders appear correctly.",
            "Connect your courier accounts for parcel tracking.",
            "Run with reply drafts for a week and correct any that are wrong.",
            "Switch on automatic replies for order status, then for stock and price.",
            "Review handed-over chats weekly to see what customers need from people.",
        ],
        "fits": [
            "The Commerce Agent in the ReckonERP <a href=\"/modules/sales_agent\">Sales AI Agent</a> module reads products, stock and orders from WooCommerce, Shopify or BigCommerce to support your customers. It tells customers where their order is, with RedX, Steadfast and Pathao tracking, and passes refunds, changes and cancellations to your team.",
            "Replies are drafts by default, with automatic replies when you switch them on. Stores and couriers are connected on one <a href=\"/integrations\">Integrations</a> page, and the agent shares one inbox with the Conversations Agent. See <a href=\"/features/ai-assisted-selling\">AI-assisted selling</a> and <a href=\"/pricing\">pricing</a>, or read <a href=\"/blog/omnichannel-ai-inbox-for-customer-messages\">the omnichannel AI inbox guide</a>. <a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is included.",
        ],
        "conclusion": [
            "Most support questions in an online store have answers that already sit in your systems. Letting an agent read those systems removes the copying and gives customers an answer at any hour.",
            "Keep money and changes with people, begin with drafts, and widen automatic replies as the answers prove right. The question where is my parcel answers itself, and your team is free for the order of twelve.",
        ],
        "faqs": [
            ("What is an AI commerce agent?", "It is an agent connected to your online store that answers customer questions about prices, stock and orders from your own data."),
            ("Which stores does it work with?", "That depends on the product. The ReckonERP Commerce Agent connects to WooCommerce, Shopify and BigCommerce stores."),
            ("Can it track deliveries?", "Yes, when your courier accounts are connected it can tell customers where their order is."),
            ("Will it issue refunds?", "No. Refunds, changes and cancellations are passed to your team."),
            ("Does it reply automatically?", "Replies are drafts by default. You can switch on automatic replies for the questions it answers well."),
        ],
    },
    {
        "slug": "ai-campaign-agent-email-sms-whatsapp",
        "title": "AI Campaign Agent for Email, SMS and WhatsApp",
        "summary": "How an AI campaign agent builds the audience, messages and follow-ups for email, SMS and WhatsApp, and tracks opens, clicks and replies.",
        "keywords": "AI campaign agent, WhatsApp marketing automation, SMS marketing Bangladesh, email campaign automation, AI marketing agent",
        "module": "sales_agent",
        "category": "Article",
        "style": "ai",
        "short": "let the agent build the audience, write the messages and plan the follow-ups, but approve the campaign yourself. Autopilot should send only what you approved, inside your hours and daily limits, and never to anyone who has opted out.",
        "story_title": "One message to everyone",
        "story": [
            "A cosmetics distributor has three thousand customer numbers collected over five years. Before Eid the owner sends all of them the same SMS about a new range. A handful reply. Some are salons that buy in bulk, some are individuals who bought one lipstick years ago, and some asked last year not to be contacted. Nobody follows up, because nobody knows who opened the message.",
            "The campaign cost money and a little goodwill, and taught the business nothing. The next one will be sent the same way, because writing different messages for different groups and tracking what happens afterwards is more work than one person can do.",
        ],
        "problem": [
            "A good campaign has several parts: choosing who should receive it, writing a message that fits them, sending at a reasonable hour, following up with those who showed interest and learning from the results. Small teams usually manage only the sending.",
            "So every customer gets the same words, follow-ups do not happen, people who opted out are messaged again and the results are a mystery. Each of those is a small failure. Together they explain why many businesses conclude that campaigns do not work for them.",
        ],
        "symptoms": [
            "Every customer receives the same message.",
            "Nobody follows up with people who clicked or replied.",
            "Messages go out late at night or all at once.",
            "There is no record of opens, clicks or replies.",
        ],
        "table": (["", "Bulk sending", "AI campaign agent"], [
            ["Audience", "The whole list.", "Built for the purpose of the campaign."],
            ["Message", "One text for everyone.", "Drafted for the audience, for you to approve."],
            ["Follow-ups", "Rarely happen.", "Planned as part of the campaign."],
            ["Timing and volume", "All at once.", "Inside your hours and daily limits."],
            ["Opt-outs", "Easy to overlook.", "Customers who opt out are not messaged again."],
            ["Results", "Unknown.", "Opens, clicks and replies tracked."],
        ]),
        "options": [
            ("Audience, messages and follow-ups", [
                "The agent begins with who. From your customer records it builds an audience that fits the aim: salons that bought in the last six months, say, and not everyone who ever placed an order. Then it drafts the message and the follow-ups that should go to people who respond or stay silent.",
                "You read the whole plan before anything is sent. Changing a sentence or removing a group takes a minute, and it is your name on the message.",
            ]),
            ("Copilot and Autopilot in campaigns", [
                "In Copilot the agent suggests the next step and you approve each message. This suits new campaigns, new audiences and anything with an offer or a price in it.",
                "In Autopilot it sends a campaign you have already approved, at the pace you allow. It works inside your sending hours and daily limits, so three thousand messages do not leave at midnight. Autopilot runs your decision; it does not invent a campaign.",
            ]),
            ("Tracking what happens next", [
                "After sending, the agent tracks opens, clicks and replies. That turns a campaign from an expense into a source of knowledge: which audience responded, which wording worked, which channel your customers prefer among email, SMS and WhatsApp.",
                "Replies land in the same inbox your team already uses, so an interested customer gets a person and not another automated message.",
            ]),
        ],
        "decide_intro": "Good campaign tools answer yes to these.",
        "decide": [
            "Can I choose the audience by what customers have actually done?",
            "Do I approve the messages before they go?",
            "Can I set sending hours and a daily limit?",
            "Are opt-outs respected automatically?",
            "Do I see opens, clicks and replies afterwards?",
        ],
        "steps_intro": "Begin with one small, well-aimed campaign.",
        "steps": [
            "Pick one aim, such as bringing back customers who have not ordered recently.",
            "Let the agent build the audience and check a sample of it yourself.",
            "Review and edit the message and follow-ups in Copilot.",
            "Set your sending hours and daily limit, then approve the campaign.",
            "Read the results, reply to interested customers and reuse what worked.",
        ],
        "fits": [
            "The Campaign Agent in the ReckonERP <a href=\"/modules/sales_agent\">Sales AI Agent</a> module runs email, SMS and WhatsApp campaigns. It builds the audience, messages and follow-ups, then tracks opens, clicks and replies. In Copilot it suggests the next step and you approve each message; in Autopilot it sends a campaign you approved, inside your hours and daily limits. Customers who opt out are never messaged again.",
            "It shares one <a href=\"/modules/crm\">CRM</a>, one inbox and one set of approvals with the other four agents. Channel usage such as SMS and WhatsApp is billed separately; see <a href=\"/pricing\">pricing</a> and <a href=\"/features/ai-assisted-selling\">AI-assisted selling</a>, or read <a href=\"/blog/copilot-vs-autopilot-ai-sales-agents\">Copilot vs Autopilot for AI sales agents</a>. <a href=\"/features/aura-ai-assistant\">Aura AI Assistance</a> is included.",
        ],
        "conclusion": [
            "Campaigns work when the right people get a fitting message at a decent hour and someone follows up. An AI campaign agent does the preparation and the tracking, and leaves the decision to send with you.",
            "Start small, approve everything, set limits and read the results. The next message before Eid goes to the salons that buy in bulk, and this time you know who answered.",
        ],
        "faqs": [
            ("What does an AI campaign agent do?", "It builds the audience, drafts the messages and follow-ups, sends approved campaigns and tracks opens, clicks and replies."),
            ("Which channels can it use?", "Email, SMS and WhatsApp."),
            ("Does it send without approval?", "No. In Copilot you approve each message, and Autopilot sends only a campaign you have already approved."),
            ("Can I limit when and how much it sends?", "Yes. It works inside the sending hours and daily limits you set."),
            ("What about people who opt out?", "Customers who opt out are not messaged again."),
        ],
    },
]

for _post in SALES_AGENT_GUIDES:
    _post["body"] = build_body(_post)


def seed_sales_agent_guides() -> list[str]:
    """Create each Sales AI Agent post as a Draft with a cover and a promotion kit, unless its slug already exists."""
    return seed_guides(SALES_AGENT_GUIDES)
