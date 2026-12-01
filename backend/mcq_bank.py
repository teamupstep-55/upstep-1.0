"""Question banks for the internship tests. CS (software engineer): frontend, backend, database, AI and Git. Commerce: accounting, economics, business, finance, tax, marketing, Excel/Tally, communication.
Each row: (topic, question, RIGHT answer, wrong 1, wrong 2, wrong 3). Letters are shuffled when seeded, so 'a' is not always right.
Every test draws 30 questions at random, balanced by QUOTAS. The bank has ~2.5x more questions than a test uses, so retries differ.
Add more any time with `flask seed-mcq` after editing this file (existing questions are never duplicated)."""
import random

QUOTAS = {  # 30 per test
    "html": 2, "css": 2, "javascript": 3, "react": 1,                      # frontend (8)
    "python": 3, "java": 2, "nodejs": 2, "http_api": 2,                    # backend (9)
    "sql": 4, "nosql_db": 2,                                               # database (6)
    "ai": 5,                                                               # AI / ML (5)
    "git": 2,                                                              # Git / GitHub (2)
}
GROUPS = {"Frontend": ("html", "css", "javascript", "react"), "Backend": ("python", "java", "nodejs", "http_api"),
          "Database": ("sql", "nosql_db"), "AI": ("ai",), "Git": ("git",)}

BANK = [
    # ---------------------------------------------------------------- HTML
    ("html", "Which HTML tag creates the largest heading?", "<h1>", "<head>", "<h6>", "<heading>"),
    ("html", "Which attribute gives alternative text for an image?", "alt", "title", "src", "href"),
    ("html", "Which tag creates a hyperlink?", "<a>", "<link>", "<url>", "<href>"),
    ("html", "Which semantic tag is meant for a group of navigation links?", "<nav>", "<div>", "<span>", "<list>"),
    ("html", "Which input type hides the characters the user types?", "password", "hidden", "secret", "text"),
    # ---------------------------------------------------------------- CSS
    ("css", "Which CSS property changes the colour of text?", "color", "font-color", "text-color", "foreground"),
    ("css", "Which property adds space OUTSIDE an element's border?", "margin", "padding", "spacing", "outline"),
    ("css", "Which display value makes children lay out in a flexible row or column?", "flex", "block", "inline", "static"),
    ("css", "Which selector targets the element with id=\"main\"?", "#main", ".main", "*main", "@main"),
    ("css", "What does position: absolute do?", "Places the element relative to its nearest positioned ancestor", "Keeps it in the normal flow", "Always fixes it to the browser window", "Centres it horizontally"),
    # ---------------------------------------------------------------- JavaScript / TypeScript
    ("javascript", "Which keyword declares a block-scoped variable that can be reassigned?", "let", "const", "var", "define"),
    ("javascript", "What does typeof \"hello\" return?", "\"string\"", "\"text\"", "\"char\"", "\"word\""),
    ("javascript", "Which array method adds an item to the END of an array?", "push()", "pop()", "shift()", "unshift()"),
    ("javascript", "What does the === operator check?", "Both value and type are equal", "Only the value", "Only the type", "It assigns a value"),
    ("javascript", "Which method turns a JSON string into a JavaScript object?", "JSON.parse()", "JSON.stringify()", "JSON.object()", "JSON.toObject()"),
    ("javascript", "What does typeof NaN return?", "\"number\"", "\"NaN\"", "\"undefined\"", "\"string\""),
    ("javascript", "Which array method returns a NEW array with every element transformed?", "map()", "forEach()", "push()", "splice()"),
    ("javascript", "What is async/await used for?", "Writing asynchronous (promise-based) code in a readable way", "Running code on several CPU cores", "Styling elements", "Connecting to a database only"),
    ("javascript", "TypeScript is best described as:", "A superset of JavaScript that adds static types", "A database language", "A CSS framework", "A replacement for HTML"),
    # ---------------------------------------------------------------- React
    ("react", "What is JSX?", "A syntax that lets you write HTML-like markup inside JavaScript", "A database query language", "A CSS preprocessor", "A Node.js package manager"),
    ("react", "Which hook stores state in a function component?", "useState", "useDom", "useClass", "useRender"),
    ("react", "How does a parent component pass data to a child component?", "Through props", "Through cookies", "Through selectors", "Through middleware"),
    ("react", "Why does React ask for a key on list items?", "To identify which items changed, were added or removed", "To style the items", "To encrypt the items", "To sort the items"),
    # ---------------------------------------------------------------- Python
    ("python", "Which of these is a Python list?", "[1, 2, 3]", "(1, 2, 3)", "{1, 2, 3}", "<1, 2, 3>"),
    ("python", "Which keyword defines a function in Python?", "def", "function", "fun", "define"),
    ("python", "What does len(\"abc\") return?", "3", "2", "4", "\"abc\""),
    ("python", "Which of these data types is immutable?", "tuple", "list", "dict", "set"),
    ("python", "How does a single-line comment start in Python?", "#", "//", "/*", "--"),
    ("python", "What is pip used for?", "Installing Python packages", "Compiling Python to C", "Formatting code", "Running a web server"),
    ("python", "What does print(2 ** 3) output?", "8", "6", "5", "23"),
    # ---------------------------------------------------------------- Java
    ("java", "Which keyword creates a new object in Java?", "new", "create", "make", "object"),
    ("java", "What is the entry point of a Java program?", "public static void main(String[] args)", "void start()", "public void run()", "static int begin()"),
    ("java", "Java source code is compiled into:", "Bytecode that runs on the JVM", "Machine code only for Windows", "HTML", "SQL scripts"),
    ("java", "Which of these is NOT a primitive type in Java?", "String", "int", "boolean", "char"),
    ("java", "Which keyword is used to inherit from another class?", "extends", "inherits", "derives", "imports"),
    ("java", "What does a static method belong to?", "The class itself, so it can be called without creating an object", "Only one particular object", "The database", "The operating system"),
    # ---------------------------------------------------------------- Node.js
    ("nodejs", "What is Node.js?", "A JavaScript runtime that runs outside the browser", "A CSS framework", "A relational database", "A web browser"),
    ("nodejs", "Which command installs a package from npm?", "npm install", "node get", "npm compile", "nodejs add"),
    ("nodejs", "Which file lists a Node project's dependencies?", "package.json", "index.html", "node.config", "server.xml"),
    ("nodejs", "Express is:", "A web framework for Node.js", "A database", "A testing browser", "A CSS preprocessor"),
    ("nodejs", "In CommonJS, which function loads a module?", "require()", "include()", "load()", "fetchModule()"),
    # ---------------------------------------------------------------- HTTP / REST / security basics
    ("http_api", "Which HTTP method is normally used to READ data?", "GET", "POST", "DELETE", "PUT"),
    ("http_api", "What does HTTP status 404 mean?", "Not Found", "Server error", "OK", "Unauthorized"),
    ("http_api", "Which HTTP status code means the request succeeded?", "200", "301", "404", "500"),
    ("http_api", "Which format do REST APIs most commonly use to exchange data?", "JSON", "PNG", "MP3", "EXE"),
    ("http_api", "What does CORS control?", "Which web origins may call an API from a browser", "How passwords are hashed", "How database indexes work", "How images are compressed"),
    ("http_api", "How should a server store user passwords?", "As a salted hash (for example bcrypt)", "As plain text", "As base64 text", "Same as the username"),
    # ---------------------------------------------------------------- SQL
    ("sql", "Which SQL statement reads data from a table?", "SELECT", "GET", "FETCH", "OPEN"),
    ("sql", "Which clause filters rows before grouping?", "WHERE", "ORDER BY", "LIMIT", "JOIN"),
    ("sql", "What does a PRIMARY KEY do?", "Uniquely identifies each row in a table", "Encrypts the table", "Sorts the table", "Copies the table"),
    ("sql", "Which function counts rows?", "COUNT(*)", "SUM(*)", "TOTAL()", "NUMBER()"),
    ("sql", "What does a JOIN do?", "Combines rows from two tables using a related column", "Deletes duplicate rows", "Creates a backup", "Renames a column"),
    ("sql", "Which clause sorts the result?", "ORDER BY", "SORT BY", "GROUP BY", "ARRANGE"),
    ("sql", "Which statement adds a new row to a table?", "INSERT INTO", "ADD ROW", "PUT", "APPEND"),
    ("sql", "What is a FOREIGN KEY?", "A column that refers to the primary key of another table", "A column that must always be empty", "A password column", "A column that is hidden"),
    ("sql", "GROUP BY is usually combined with:", "Aggregate functions such as COUNT or SUM", "Only the DROP statement", "Only images", "Only comments"),
    # ---------------------------------------------------------------- NoSQL and database concepts
    ("nosql_db", "MongoDB stores data as:", "JSON-like documents", "Rows in fixed tables only", "Spreadsheets", "Plain text files"),
    ("nosql_db", "Which of these is a NoSQL database?", "MongoDB", "MySQL", "PostgreSQL", "SQLite"),
    ("nosql_db", "Redis is most often used as:", "An in-memory key-value store or cache", "A word processor", "A CSS library", "A version control tool"),
    ("nosql_db", "What is a database index for?", "Making lookups faster (at the cost of extra storage and slower writes)", "Encrypting data", "Deleting old rows", "Drawing charts"),
    ("nosql_db", "In ACID, what does the letter A stand for?", "Atomicity", "Availability", "Accuracy", "Automation"),
    # ---------------------------------------------------------------- AI / ML
    ("ai", "What does AI stand for?", "Artificial Intelligence", "Automated Internet", "Applied Interface", "Advanced Input"),
    ("ai", "Machine learning means:", "Computers learn patterns from data instead of following only fixed rules", "Machines repairing themselves", "Writing HTML faster", "Storing data in tables"),
    ("ai", "Supervised learning is trained on:", "Labelled examples (inputs with the correct answers)", "Only unlabelled data", "No data at all", "Only images"),
    ("ai", "Which Python library is widely used for classical machine learning?", "scikit-learn", "Bootstrap", "jQuery", "Laravel"),
    ("ai", "Overfitting means a model:", "Does very well on training data but poorly on new data", "Is too small to train", "Cannot be saved", "Uses too little memory"),
    ("ai", "Neural networks are loosely inspired by:", "Connected neurons in the brain", "Spreadsheets", "Relational tables", "Web servers"),
    ("ai", "NLP stands for:", "Natural Language Processing", "New Logic Programming", "Network Layer Protocol", "Numeric Linear Programming"),
    ("ai", "What is a training set?", "Data used to teach a model", "A list of bugs", "A set of passwords", "A folder of screenshots"),
    ("ai", "Predicting the price of a house is what kind of task?", "Regression", "Classification", "Translation", "Compression"),
    ("ai", "What does LLM stand for?", "Large Language Model", "Low Level Machine", "Linear Logic Method", "Linked List Manager"),
    ("ai", "In generative AI, a prompt is:", "The input or instruction given to the model", "The model's weights", "A type of GPU", "An error message"),
    ("ai", "Which of these is a deep learning framework?", "PyTorch", "Pandas", "Matplotlib", "Flask"),
    ("ai", "A 'hallucination' in an AI model means:", "A confident answer that is wrong or made up", "A crash of the server", "A very slow reply", "An answer in another language"),
    # ---------------------------------------------------------------- Git / GitHub
    ("git", "Which command copies a remote repository to your computer?", "git clone", "git copy", "git fetch-all", "git download"),
    ("git", "Which command stages changes for the next commit?", "git add", "git save", "git push", "git commit"),
    ("git", "Which command records your staged changes in history?", "git commit", "git store", "git record", "git stage-all"),
    ("git", "Which command uploads your local commits to GitHub?", "git push", "git upload", "git send", "git export"),
    ("git", "What is the difference between Git and GitHub?", "Git is the version-control tool; GitHub is a website that hosts repositories", "They are the same thing", "Git is a website; GitHub is a command", "GitHub is a programming language"),
    ("git", "What is a .gitignore file for?", "Listing files that Git should not track", "Deleting the repository", "Storing passwords", "Speeding up the internet"),
]


COMMERCE_QUOTAS = {  # 30 per test
    "accounting": 6, "economics": 4, "business": 4, "finance": 4, "tax": 3, "marketing": 3, "excel_tally": 3, "communication": 3,
}
TRACK_QUOTAS = {"cs": QUOTAS, "commerce": COMMERCE_QUOTAS}

COMMERCE_BANK = [
    # ---------------------------------------------------------------- Accounting
    ("accounting", "What is the accounting equation?", "Assets = Liabilities + Equity", "Assets = Liabilities - Equity", "Assets + Liabilities = Equity", "Equity = Assets + Liabilities"),
    ("accounting", "Which of these is a current asset?", "Cash", "Building", "Machinery", "Furniture"),
    ("accounting", "In double-entry bookkeeping, every transaction affects:", "At least two accounts", "Only one account", "Only the cash account", "Only asset accounts"),
    ("accounting", "Money received is recorded on which side of the cash account?", "Debit", "Credit", "Both sides", "Neither side"),
    ("accounting", "Which of these is a liability?", "Creditors (accounts payable)", "Debtors", "Closing stock", "Cash in hand"),
    ("accounting", "Depreciation means:", "A fall in the value of a fixed asset due to use or time", "A rise in the value of an asset", "A cash payment to a supplier", "A tax paid to the government"),
    ("accounting", "The balance sheet shows:", "Assets, liabilities and capital on a particular date", "Profit for the year only", "Only cash received", "Only sales and purchases"),
    ("accounting", "The profit and loss account shows:", "Income and expenses for a period", "Assets and liabilities on a date", "Only the bank balance", "Only the owner's capital"),
    ("accounting", "The journal is also called the:", "Book of original entry", "Final account", "Bank statement", "Trial balance"),
    ("accounting", "A trial balance is prepared to check that:", "Total debits equal total credits", "Profit is correct", "Tax is paid", "Stock is complete"),
    ("accounting", "Which of these is a revenue expense?", "Rent paid", "Purchase of machinery", "Purchase of land", "Construction of a building"),
    ("accounting", "Capital in accounting means:", "The amount invested by the owner in the business", "The amount owed to the bank", "The profit of the year", "The cost of goods sold"),
    ("accounting", "Gross profit is calculated as:", "Net sales minus cost of goods sold", "Net sales plus cost of goods sold", "Net sales minus all expenses", "Net profit plus tax"),
    ("accounting", "A bank reconciliation statement compares:", "The cash book balance with the passbook balance", "Sales with purchases", "Assets with capital", "Profit with tax"),
    # ---------------------------------------------------------------- Economics
    ("economics", "According to the law of demand, when the price rises, the quantity demanded usually:", "Falls", "Rises", "Stays the same", "Doubles"),
    ("economics", "GDP stands for:", "Gross Domestic Product", "General Domestic Price", "Gross Dividend Payment", "Government Debt Plan"),
    ("economics", "Inflation means:", "A general rise in prices over time", "A fall in all prices", "A rise in exports only", "A fall in population"),
    ("economics", "Microeconomics mainly studies:", "Individual households and firms", "The whole economy only", "Only the government budget", "Only international trade"),
    ("economics", "Opportunity cost is:", "The value of the next best alternative given up", "The money spent on a product", "The profit earned", "The tax paid"),
    ("economics", "Which institution is India's central bank?", "Reserve Bank of India", "State Bank of India", "SEBI", "NABARD"),
    ("economics", "A normal demand curve slopes:", "Downward from left to right", "Upward from left to right", "Horizontally", "Vertically"),
    ("economics", "Scarcity means:", "Resources are limited but wants are unlimited", "There is too much of everything", "Prices never change", "Only the rich can buy"),
    ("economics", "A market with only one seller is called a:", "Monopoly", "Oligopoly", "Perfect competition", "Duopoly"),
    ("economics", "Fiscal policy is mainly carried out through:", "Government taxes and spending", "Interest rates set by banks", "Stock market rules", "Exchange of currency notes"),
    # ---------------------------------------------------------------- Business studies / management
    ("business", "Which of these is a core function of management?", "Planning", "Typing", "Billing", "Shipping"),
    ("business", "SWOT analysis stands for:", "Strengths, Weaknesses, Opportunities, Threats", "Sales, Work, Orders, Targets", "Stocks, Wages, Overheads, Taxes", "Systems, Workflows, Operations, Teams"),
    ("business", "A sole proprietorship is owned by:", "One person", "Two to twenty people", "The government", "Shareholders"),
    ("business", "Shareholders of a company are its:", "Owners", "Customers only", "Suppliers", "Auditors"),
    ("business", "Limited liability means an owner's loss is limited to:", "The amount they invested in the company", "Nothing at all", "Their entire personal property", "Twice their investment"),
    ("business", "Which form of business needs at least two members?", "Partnership", "Sole proprietorship", "One Person Company", "Hindu Undivided Family business"),
    ("business", "A mission statement describes:", "Why the organisation exists and what it does", "Last year's profit", "The list of employees", "The office address"),
    ("business", "MVP in startups stands for:", "Minimum Viable Product", "Maximum Value Price", "Most Valuable Partner", "Main Vendor Plan"),
    ("business", "Delegation means:", "Giving work and authority to someone else", "Doing all work yourself", "Firing an employee", "Closing a department"),
    # ---------------------------------------------------------------- Finance and banking
    ("finance", "KYC stands for:", "Know Your Customer", "Keep Your Cash", "Key Yearly Check", "Know Your Company"),
    ("finance", "UPI stands for:", "Unified Payments Interface", "United Payment Index", "Universal Price Invoice", "User Payment Identity"),
    ("finance", "A cheque is:", "A written order to a bank to pay a stated sum", "A type of loan", "A share certificate", "A tax receipt"),
    ("finance", "Simple interest is calculated as:", "(Principal x Rate x Time) / 100", "Principal + Rate + Time", "Principal / Rate", "(Rate x Time) / Principal"),
    ("finance", "An IFSC code identifies:", "A bank branch", "A person's PAN", "A company's GST number", "A credit card"),
    ("finance", "Interest on a savings account is paid by:", "The bank to the depositor", "The depositor to the bank", "The government to the bank", "The RBI to the depositor"),
    ("finance", "An equity share represents:", "Ownership in a company", "A loan to a company", "A bank deposit", "A tax refund"),
    ("finance", "SIP in mutual funds stands for:", "Systematic Investment Plan", "Simple Interest Payment", "Share Index Price", "Secure Income Policy"),
    ("finance", "Which body regulates the securities (stock) market in India?", "SEBI", "IRDAI", "TRAI", "FSSAI"),
    # ---------------------------------------------------------------- Tax and GST
    ("tax", "GST stands for:", "Goods and Services Tax", "General Sales Tax", "Government Service Transfer", "Goods and Stock Trade"),
    ("tax", "GST is a:", "Indirect tax", "Direct tax", "Wealth tax", "Property fine"),
    ("tax", "Income tax is a:", "Direct tax", "Indirect tax", "Sales tax", "Customs duty"),
    ("tax", "A PAN card is issued by the:", "Income Tax Department", "Reserve Bank of India", "Election Commission", "Ministry of Education"),
    ("tax", "Which of these is an indirect tax?", "Customs duty", "Income tax", "Capital gains tax", "Corporate income tax"),
    ("tax", "Input Tax Credit (ITC) lets a business:", "Reduce the GST it pays by the GST paid on its purchases", "Avoid paying any tax", "Claim income tax refund", "Get a free loan"),
    ("tax", "TDS stands for:", "Tax Deducted at Source", "Total Duty on Sales", "Trade Deposit Scheme", "Tax Deposit Statement"),
    # ---------------------------------------------------------------- Marketing
    ("marketing", "The 4 Ps of marketing are:", "Product, Price, Place, Promotion", "People, Profit, Plan, Policy", "Product, Packing, Payment, Profit", "Price, Purchase, Pitch, Process"),
    ("marketing", "A target market is:", "The group of customers a business wants to reach", "The place where goods are made", "A type of discount", "A government office"),
    ("marketing", "Branding is:", "A name, design or identity that sets a product apart", "A kind of tax", "A bank loan", "A warehouse"),
    ("marketing", "SEO stands for:", "Search Engine Optimization", "Sales Entry Office", "Social Engagement Order", "Secure Email Option"),
    ("marketing", "CRM stands for:", "Customer Relationship Management", "Cost Revenue Margin", "Central Record Manager", "Credit Risk Model"),
    ("marketing", "Market segmentation means:", "Dividing a market into groups of similar customers", "Closing a market", "Selling only online", "Lowering all prices"),
    ("marketing", "ROI stands for:", "Return on Investment", "Rate of Inflation", "Records of Income", "Rise of Interest"),
    # ---------------------------------------------------------------- Excel and Tally
    ("excel_tally", "Which Excel function adds numbers?", "SUM", "ADDALL", "PLUS", "TOTALS"),
    ("excel_tally", "A formula in Excel starts with:", "=", "#", "@", "&"),
    ("excel_tally", "VLOOKUP is used to:", "Find a value in the first column of a table and return a value from another column", "Add up a column", "Draw a chart", "Sort a list"),
    ("excel_tally", "Tally Prime is mainly used for:", "Accounting, billing and inventory", "Video editing", "Writing code", "Designing posters"),
    ("excel_tally", "Which Excel feature quickly summarises large data?", "PivotTable", "Spell check", "Word Art", "Page break"),
    ("excel_tally", "What does =AVERAGE(2,4,6) return?", "4", "6", "12", "3"),
    ("excel_tally", "$A$1 in Excel is a:", "Absolute reference", "Relative reference", "Text value", "Chart name"),
    # ---------------------------------------------------------------- Communication
    ("communication", "Which is an example of formal written communication?", "An official email to a client", "A meme to a friend", "A voice note to a cousin", "A social media story"),
    ("communication", "Active listening means:", "Paying full attention, understanding and responding", "Waiting for your turn to talk", "Looking at your phone", "Interrupting to give advice"),
    ("communication", "Body language is:", "Non-verbal communication", "Written communication", "A programming language", "A type of report"),
    ("communication", "A professional email should have:", "A clear subject line", "Only emojis", "No greeting", "All capital letters"),
    ("communication", "Teamwork means:", "Working together towards a shared goal", "Working alone", "Competing with colleagues", "Avoiding meetings"),
    ("communication", "What is an agenda for a meeting?", "A list of topics to be discussed", "The meeting's snacks", "A seating chart", "The company's profit"),
]

def rows_for_insert(track="cs"):
    """(track, topic, question, a, b, c, d, correct_letter). The right answer cycles through a, b, c, d so every letter is right equally often."""
    out = []
    for i, (topic, q, right, *wrong) in enumerate(BANK if track == "cs" else COMMERCE_BANK):
        random.Random(i).shuffle(wrong)
        pos = i % 4
        opts = wrong[:pos] + [right] + wrong[pos:]
        out.append((track, topic, q, *opts, "abcd"[pos]))
    return out


def seed():
    """Insert any question that is not in the database yet. Returns how many were added."""
    import db
    n = 0
    for track in ("cs", "commerce"):
        for r in rows_for_insert(track):
            n += db.run("""insert into mcq_questions (track, topic, question, option_a, option_b, option_c, option_d, correct)
                           values (%s,%s,%s,%s,%s,%s,%s,%s) on conflict (question) do nothing""", r)
    return n
