import re

class NameRecognizer:
    """
    Lightweight name recognizer with Slavic + English names support.
    Handles nicknames and fuzzy matching.
    """

    def __init__(self):
        # Base names (English + Slavic, Christian)
        self.name_map = {
            # Russian / Ukrainian
            "аня": "Анастасия", "настя": "Анастасия",
            "саша": "Александр", "саня": "Александр",
            "лена": "Елена", "лёня": "Леонид", "оля": "Ольга",
            "влад": "Владимир", "вадим": "Вадим", "вася": "Василий",
            "катя": "Екатерина", "катяра": "Екатерина",
            "паша": "Павел", "жора": "Георгий", "гриша": "Григорий",
            "маша": "Мария", "дашка": "Дарья", "дарья": "Дарья",
            "толя": "Анатолий", "антоша": "Антон",
            "сережа": "Сергей", "серёжа": "Сергей",
            "юра": "Юрий", "андрей": "Андрей",
            "миша": "Михаил", "денис": "Денис",
            "игорь": "Игорь", "никита": "Никита",
            "ирина": "Ирина", "инна": "Инна",
            "лариса": "Лариса", "наташа": "Наталья",
            "наталка": "Наталья", "алена": "Алена", "алёна": "Алена",
            "тема": "Артем", "артём": "Артем",
            "алексей": "Алексей", "леша": "Алексей", "лёша": "Алексей",
            "коля": "Николай", "николай": "Николай",
            # English
            "john": "John", "mike": "Michael", "michael": "Michael",
            "kate": "Katherine", "katie": "Katherine",
            "alex": "Alexander", "alexander": "Alexander",
            "anna": "Anna", "anya": "Anastasia", "anastasia": "Anastasia",
            "peter": "Peter", "paul": "Paul",
            "mark": "Mark", "mary": "Mary",
            "george": "George", "sergey": "Sergey",
            "dasha": "Daria", "ivan": "Ivan",
            "vladimir": "Vladimir", "nikolai": "Nikolai",
        }

        # Compiled regex for name phrases
        self.patterns = [
            re.compile(r"(?:меня зовут|я|мое имя|моё имя|my name is|i am|i'm)\s+([A-Za-zА-Яа-яЁё\-]+)", re.IGNORECASE),
            re.compile(r"^([A-Za-zА-Яа-яЁё\-]+)[\.\!\s]*$", re.IGNORECASE),  # simple single-word input
        ]

        # Clarification counter
        self.attempts = 0
        self.confirmed = False
        self.last_guess = None

    # -------------------------------------------------------
    # Extract name from user input
    # -------------------------------------------------------
    def extract_name(self, text: str) -> str | None:
        if not text or len(text) < 2:
            return None

        text = text.strip().lower()

        # 1. Try regex patterns (phrases like "Меня зовут...")
        for pattern in self.patterns:
            match = pattern.search(text)
            if match:
                word = match.group(1).lower().strip("-–")
                normalized = self.normalize_name(word)
                if normalized:
                    self.reset_clarifications()
                    return normalized

        # 2. Try fuzzy word-by-word scan
        for word in re.findall(r"[A-Za-zА-Яа-яЁё\-]+", text):
            normalized = self.normalize_name(word)
            if normalized:
                self.reset_clarifications()
                return normalized

        # 3. No match → maybe need clarification
        self.last_guess = None
        self.attempts += 1
        if self.attempts < 3:
            return None
        else:
            self.confirmed = True
            return None

    # -------------------------------------------------------
    # Normalize or map name variant to canonical form
    # -------------------------------------------------------
    def normalize_name(self, name: str) -> str | None:
        name = name.lower().strip()
        if name in self.name_map:
            return self.name_map[name]
        # If unknown but alphabetic and looks like a name
        if re.match(r"^[A-Za-zА-Яа-яЁё\-]{3,20}$", name):
            return name.capitalize()
        return None

    def reset_clarifications(self):
        self.attempts = 0
        self.confirmed = True
        self.last_guess = None
