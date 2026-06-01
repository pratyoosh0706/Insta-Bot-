import re

ADMISSION_KEYWORDS = [
    r"\bjoin\b", r"\badmission\b", r"\binterested\b", r"\bfees?\b",
    r"\benroll\b", r"\bcourse details\b", r"\bregister\b", r"\bsign up\b",
    r"\bapply\b", r"\bwant to (join|study|learn)\b", r"\bhow to (join|apply|enroll)\b",
    r"\bclass(es)?\b", r"\btuition\b",
]

HUMAN_ESCALATION_KEYWORDS = [
    r"\bcall me\b", r"\btalk to (teacher|someone|human|person)\b",
    r"\bcounsell?or\b", r"\bcontact me\b", r"\bhuman support\b",
    r"\bspeak to\b", r"\bconnect me\b", r"\bcall (me|back|now)\b",
    r"\bphone\b", r"\bwhatsapp\b",
]


def detect_admission_intent(text: str) -> bool:
    lower = text.lower()
    return any(re.search(p, lower) for p in ADMISSION_KEYWORDS)


def detect_human_escalation(text: str) -> bool:
    lower = text.lower()
    return any(re.search(p, lower) for p in HUMAN_ESCALATION_KEYWORDS)


def extract_possible_name(text: str) -> str:
    patterns = [
        r"(?:my name is|i am|i'm|call me)\s+([A-Za-z\s]+)",
        r"(?:this is)\s+([A-Za-z\s]+)",
    ]
    for p in patterns:
        match = re.search(p, text, re.IGNORECASE)
        if match:
            return match.group(1).strip().title()
    return ""


def extract_phone(text: str) -> str:
    match = re.search(r"(\+?\d{1,4}[-.\s]?)?\(?\d{3,5}\)?[-.\s]?\d{3}[-.\s]?\d{4,5}", text)
    return match.group(0).strip() if match else ""


def extract_course_interest(text: str) -> str:
    courses = [
        r"(icse|cbse|ssc|hsc|igc?|cambridge|international)",
        r"(coding|robotics|art|music|chess|creative writing|public speaking)",
        r"(math|science|english|physics|chemistry|biology|computer)",
        r"(hobby|curricul[ua]m)",
    ]
    for group in courses:
        match = re.search(group, text, re.IGNORECASE)
        if match:
            return match.group(0).capitalize()
    return ""


def extract_online_offline(text: str) -> str:
    if re.search(r"\bonline\b", text, re.IGNORECASE):
        return "online"
    if re.search(r"\boffline\b", text, re.IGNORECASE):
        return "offline"
    return ""
